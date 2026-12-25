from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio.session import AsyncSession

from core.platform_plans import FREE_TEXT_NAME_CALLS, PLAN_CATALOG, yuan_from_cents
from models.platform import (
    ApiUsageRecord,
    BalanceTransaction,
    PlatformOrder,
    UserPlanEntitlement,
    UserWallet,
)
from repository.invite_repo import GrowthRepository


class PlatformRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_wallet(self, user_id: int) -> UserWallet:
        wallet = await self.session.scalar(
            select(UserWallet).where(UserWallet.user_id == user_id).with_for_update()
        )
        if wallet:
            return wallet

        wallet = UserWallet(user_id=user_id, balance_cents=0, bonus_balance=0)
        self.session.add(wallet)
        await self.session.flush()
        return wallet

    async def recharge_paid(self, user_id: int, amount_cents: int) -> PlatformOrder:
        async with self.session.begin():
            wallet = await self.get_or_create_wallet(user_id)
            order = PlatformOrder(
                order_no=self._build_order_no("RC"),
                user_id=user_id,
                order_type="recharge",
                amount_cents=amount_cents,
                status="paid",
                payment_channel="test_mode",
                paid_time=datetime.now(),
            )
            self.session.add(order)
            await self.session.flush()

            wallet.balance_cents += amount_cents
            wallet.updated_time = datetime.now()
            self.session.add(
                BalanceTransaction(
                    user_id=user_id,
                    order_id=order.id,
                    amount_cents=amount_cents,
                    balance_after_cents=wallet.balance_cents,
                    transaction_type="recharge",
                    description="测试模式充值到账",
                )
            )
            await GrowthRepository(self.session).award_commission_if_eligible(order)
        return order

    async def purchase_plan_paid(self, user_id: int, plan_code: str) -> PlatformOrder:
        plan = PLAN_CATALOG[plan_code]
        async with self.session.begin():
            wallet = await self.get_or_create_wallet(user_id)
            order = PlatformOrder(
                order_no=self._build_order_no("PK"),
                user_id=user_id,
                order_type="package",
                plan_code=plan.code,
                amount_cents=plan.price_cents,
                status="paid",
                payment_channel="test_mode",
                paid_time=datetime.now(),
            )
            self.session.add(order)
            await self.session.flush()

            if (wallet.balance_cents + (wallet.bonus_balance or 0)) >= plan.price_cents:
                self._deduct_wallet_for_consumption(wallet, plan.price_cents)
                wallet.updated_time = datetime.now()
                self.session.add(
                    BalanceTransaction(
                        user_id=user_id,
                        order_id=order.id,
                        amount_cents=-plan.price_cents,
                        balance_after_cents=wallet.balance_cents,
                        transaction_type="package_purchase",
                        description=f"购买套餐：{plan.name}",
                    )
                )

            expires_at = None
            if plan.duration_days:
                expires_at = datetime.now() + timedelta(days=plan.duration_days)

            self.session.add(
                UserPlanEntitlement(
                    user_id=user_id,
                    order_id=order.id,
                    plan_code=plan.code,
                    remaining_name_calls=None if plan.unlimited else 1,
                    remaining_image_calls=None if plan.unlimited else (1 if plan.includes_image else 0),
                    unlimited=1 if plan.unlimited else 0,
                    expires_at=expires_at,
                    status="active",
                )
            )
            growth_repo = GrowthRepository(self.session)
            if plan.code == "distributor_premium":
                await growth_repo.upgrade_to_distributor(user_id)
            await growth_repo.award_commission_if_eligible(order)
        return order

    async def count_free_text_name_used(self, user_id: int) -> int:
        count = await self.session.scalar(
            select(func.count(ApiUsageRecord.id)).where(
                ApiUsageRecord.user_id == user_id,
                ApiUsageRecord.call_type == "text_name",
                ApiUsageRecord.billing_type == "free",
            )
        )
        return int(count or 0)

    async def free_text_name_quota(self, user_id: int) -> int:
        invite_bonus = await GrowthRepository(self.session).count_invite_bonus_calls(user_id)
        return FREE_TEXT_NAME_CALLS + invite_bonus

    async def count_total_api_calls(self, user_id: int) -> int:
        count = await self.session.scalar(
            select(func.count(ApiUsageRecord.id)).where(ApiUsageRecord.user_id == user_id)
        )
        return int(count or 0)

    async def list_active_entitlements(self, user_id: int) -> list[UserPlanEntitlement]:
        now = datetime.now()
        result = await self.session.scalars(
            select(UserPlanEntitlement)
            .where(
                UserPlanEntitlement.user_id == user_id,
                UserPlanEntitlement.status == "active",
            )
            .order_by(UserPlanEntitlement.unlimited.desc(), UserPlanEntitlement.created_time.asc())
        )
        entitlements = []
        for item in result:
            if item.expires_at and item.expires_at <= now:
                item.status = "expired"
                continue
            entitlements.append(item)
        await self.session.commit()
        return entitlements

    async def list_recent_orders(self, user_id: int, limit: int = 10) -> list[PlatformOrder]:
        result = await self.session.scalars(
            select(PlatformOrder)
            .where(PlatformOrder.user_id == user_id)
            .order_by(PlatformOrder.created_time.desc())
            .limit(limit)
        )
        return list(result)

    async def authorize_and_record_call(
        self,
        user_id: int,
        call_type: str,
        endpoint: str,
        request_summary: str | None = None,
    ) -> tuple[str, str | None]:
        async with self.session.begin():
            if call_type == "text_name":
                free_used = await self.count_free_text_name_used(user_id)
                free_quota = await self.free_text_name_quota(user_id)
                if free_used < free_quota:
                    self.session.add(
                        ApiUsageRecord(
                            user_id=user_id,
                            call_type=call_type,
                            endpoint=endpoint,
                            billing_type="free",
                            request_summary=request_summary,
                        )
                    )
                    return "free", None

            entitlement = await self._select_entitlement_for_update(user_id, call_type)
            if not entitlement:
                if call_type == "text_name":
                    balance_plan_code = await self._try_pay_text_name_with_balance(
                        user_id=user_id,
                        endpoint=endpoint,
                        request_summary=request_summary,
                    )
                    if balance_plan_code:
                        return "balance", balance_plan_code
                return "denied", None

            plan_code = entitlement.plan_code
            if not entitlement.unlimited:
                if call_type == "text_name":
                    entitlement.remaining_name_calls = max((entitlement.remaining_name_calls or 0) - 1, 0)
                if call_type == "image":
                    entitlement.remaining_image_calls = max((entitlement.remaining_image_calls or 0) - 1, 0)
                if (entitlement.remaining_name_calls or 0) <= 0 and (entitlement.remaining_image_calls or 0) <= 0:
                    entitlement.status = "used"

            self.session.add(
                ApiUsageRecord(
                    user_id=user_id,
                    call_type=call_type,
                    endpoint=endpoint,
                    billing_type="package",
                    plan_code=plan_code,
                    entitlement_id=entitlement.id,
                    request_summary=request_summary,
                )
            )
            return "package", plan_code

    async def _select_entitlement_for_update(
        self,
        user_id: int,
        call_type: str,
    ) -> UserPlanEntitlement | None:
        now = datetime.now()
        result = await self.session.scalars(
            select(UserPlanEntitlement)
            .where(
                UserPlanEntitlement.user_id == user_id,
                UserPlanEntitlement.status == "active",
            )
            .order_by(UserPlanEntitlement.unlimited.desc(), UserPlanEntitlement.created_time.asc())
            .with_for_update()
        )
        for item in result:
            if item.expires_at and item.expires_at <= now:
                item.status = "expired"
                continue
            if item.unlimited:
                return item
            if call_type == "text_name" and (item.remaining_name_calls or 0) > 0:
                return item
            if call_type == "image" and (item.remaining_image_calls or 0) > 0:
                return item
        return None

    async def _try_pay_text_name_with_balance(
        self,
        user_id: int,
        endpoint: str,
        request_summary: str | None,
    ) -> str | None:
        plan = PLAN_CATALOG["basic_once"]
        wallet = await self.get_or_create_wallet(user_id)
        if (wallet.balance_cents + (wallet.bonus_balance or 0)) < plan.price_cents:
            return None

        order = PlatformOrder(
            order_no=self._build_order_no("US"),
            user_id=user_id,
            order_type="usage",
            plan_code=plan.code,
            amount_cents=plan.price_cents,
            status="paid",
            payment_channel="balance",
            paid_time=datetime.now(),
        )
        self.session.add(order)
        await self.session.flush()

        self._deduct_wallet_for_consumption(wallet, plan.price_cents)
        wallet.updated_time = datetime.now()
        self.session.add(
            BalanceTransaction(
                user_id=user_id,
                order_id=order.id,
                amount_cents=-plan.price_cents,
                balance_after_cents=wallet.balance_cents,
                transaction_type="api_usage",
                description="余额支付基础单次起名",
            )
        )
        self.session.add(
            ApiUsageRecord(
                user_id=user_id,
                call_type="text_name",
                endpoint=endpoint,
                billing_type="balance",
                plan_code=plan.code,
                request_summary=request_summary,
            )
        )
        return plan.code

    @staticmethod
    def _deduct_wallet_for_consumption(wallet: UserWallet, amount_cents: int) -> None:
        cash_used = min(wallet.balance_cents, amount_cents)
        wallet.balance_cents -= cash_used
        remaining = amount_cents - cash_used
        if remaining > 0:
            wallet.bonus_balance = max((wallet.bonus_balance or 0) - remaining, 0)

    @staticmethod
    def _build_order_no(prefix: str) -> str:
        return f"{prefix}{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid4().hex[:10]}"


def order_to_out(order: PlatformOrder) -> dict:
    return {
        "order_no": order.order_no,
        "order_type": order.order_type,
        "plan_code": order.plan_code,
        "amount_yuan": yuan_from_cents(order.amount_cents),
        "status": order.status,
        "payment_channel": order.payment_channel,
        "paid_time": order.paid_time,
    }
