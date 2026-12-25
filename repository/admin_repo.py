from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import aliased

from core.platform_plans import yuan_from_cents
from core.user_deletion import STATUS_ACTIVE, STATUS_DELETED, STATUS_PENDING_DELETION, anonymize_user
from models.feedback import CustomerFeedback
from models.invite import InviteRecord, RewardRecord, UserInviteCode
from models.platform import ApiUsageRecord, BalanceTransaction, PlatformOrder, UserPlanEntitlement, UserWallet
from models.user import User
from repository.invite_repo import REWARD_STATUS_CREDITED
from schemas.admin_schemas import (
    AdminCommissionOut,
    AdminDeletionRequestOut,
    AdminDistributorOut,
    AdminFeedbackOut,
    AdminInviteRecordOut,
    AdminInviteStatsOut,
    AdminOrderDetailOut,
    AdminOrderOut,
    AdminPageOut,
    AdminUserDetailOut,
    AdminUserOut,
)


def _offset(page: int, size: int) -> int:
    return (page - 1) * size


def _user_to_out(user: User) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        account_status=user.account_status,
        is_admin=bool(user.is_admin),
        deletion_requested_at=user.deletion_requested_at,
    )


def _order_to_out(order: PlatformOrder, user_email: str | None = None) -> AdminOrderOut:
    return AdminOrderOut(
        id=order.id,
        order_no=order.order_no,
        user_id=order.user_id,
        user_email=user_email,
        order_type=order.order_type,
        plan_code=order.plan_code,
        amount_yuan=yuan_from_cents(order.amount_cents),
        status=order.status,
        payment_channel=order.payment_channel,
        created_time=order.created_time,
        paid_time=order.paid_time,
    )


def _feedback_to_out(feedback: CustomerFeedback) -> AdminFeedbackOut:
    return AdminFeedbackOut(
        id=feedback.id,
        user_id=feedback.user_id,
        content=feedback.content,
        images=feedback.images,
        status=feedback.status,
        created_at=feedback.created_at,
        resolved_at=feedback.resolved_at,
        resolved_by=feedback.resolved_by,
    )


class AdminRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_users(self, page: int, size: int, email: str | None = None) -> AdminPageOut:
        conditions = []
        if email:
            conditions.append(User.email.ilike(f"%{email}%"))

        total = await self.session.scalar(select(func.count(User.id)).where(*conditions))
        result = await self.session.scalars(
            select(User)
            .where(*conditions)
            .order_by(User.id.desc())
            .offset(_offset(page, size))
            .limit(size)
        )
        return AdminPageOut(items=[_user_to_out(user) for user in result], page=page, size=size, total=int(total or 0))

    async def get_user_detail(self, user_id: int) -> AdminUserDetailOut | None:
        user = await self.session.get(User, user_id)
        if not user:
            return None

        wallet = await self.session.scalar(select(UserWallet).where(UserWallet.user_id == user_id))
        invite_code = await self.session.scalar(select(UserInviteCode).where(UserInviteCode.user_id == user_id))
        total_orders = await self.session.scalar(select(func.count(PlatformOrder.id)).where(PlatformOrder.user_id == user_id))
        total_api_calls = await self.session.scalar(select(func.count(ApiUsageRecord.id)).where(ApiUsageRecord.user_id == user_id))

        return AdminUserDetailOut(
            id=user.id,
            email=user.email,
            username=user.username,
            account_status=user.account_status,
            is_admin=bool(user.is_admin),
            deletion_requested_at=user.deletion_requested_at,
            invite_code=invite_code.invite_code if invite_code else None,
            is_distributor=bool(invite_code.is_distributor) if invite_code else False,
            balance_yuan=yuan_from_cents(wallet.balance_cents) if wallet else 0,
            bonus_balance_yuan=yuan_from_cents(wallet.bonus_balance or 0) if wallet else 0,
            total_orders=int(total_orders or 0),
            total_api_calls=int(total_api_calls or 0),
        )

    async def update_user_status(self, user_id: int, status: str) -> AdminUserOut | None:
        user = await self.session.get(User, user_id)
        if not user or user.account_status == STATUS_DELETED:
            return None
        user.account_status = status
        if status == STATUS_ACTIVE:
            user.deletion_requested_at = None
        await self.session.commit()
        await self.session.refresh(user)
        return _user_to_out(user)

    async def list_user_invites(self, user_id: int, page: int, size: int) -> AdminPageOut:
        invitee = aliased(User)
        total = await self.session.scalar(
            select(func.count(InviteRecord.id)).where(InviteRecord.inviter_id == user_id)
        )
        rows = await self.session.execute(
            select(InviteRecord, invitee.email, invitee.username)
            .outerjoin(invitee, invitee.id == InviteRecord.invitee_id)
            .where(InviteRecord.inviter_id == user_id)
            .order_by(InviteRecord.created_at.desc(), InviteRecord.id.desc())
            .offset(_offset(page, size))
            .limit(size)
        )
        items = [
            AdminInviteRecordOut(
                id=record.id,
                inviter_id=record.inviter_id,
                invitee_id=record.invitee_id,
                invitee_email=email,
                invitee_username=username,
                invite_code=record.invite_code,
                is_distributor=bool(record.is_distributor),
                created_at=record.created_at,
            )
            for record, email, username in rows
        ]
        return AdminPageOut(items=items, page=page, size=size, total=int(total or 0))

    async def list_orders(
        self,
        page: int,
        size: int,
        user_id: int | None = None,
        user_email: str | None = None,
        status: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> AdminPageOut:
        conditions = []
        if user_id:
            conditions.append(PlatformOrder.user_id == user_id)
        if status:
            conditions.append(PlatformOrder.status == status)
        if start_time:
            conditions.append(PlatformOrder.created_time >= start_time)
        if end_time:
            conditions.append(PlatformOrder.created_time <= end_time)
        if user_email:
            conditions.append(User.email.ilike(f"%{user_email}%"))

        base = select(PlatformOrder, User.email).outerjoin(User, User.id == PlatformOrder.user_id).where(*conditions)
        total = await self.session.scalar(
            select(func.count(PlatformOrder.id)).select_from(PlatformOrder).outerjoin(User, User.id == PlatformOrder.user_id).where(*conditions)
        )
        rows = await self.session.execute(
            base.order_by(PlatformOrder.created_time.desc(), PlatformOrder.id.desc())
            .offset(_offset(page, size))
            .limit(size)
        )
        items = [_order_to_out(order, email) for order, email in rows]
        return AdminPageOut(items=items, page=page, size=size, total=int(total or 0))

    async def get_order_detail(self, order_id: int) -> AdminOrderDetailOut | None:
        row = await self.session.execute(
            select(PlatformOrder, User.email)
            .outerjoin(User, User.id == PlatformOrder.user_id)
            .where(PlatformOrder.id == order_id)
        )
        item = row.first()
        if not item:
            return None
        order, email = item

        entitlement_rows = await self.session.scalars(select(UserPlanEntitlement).where(UserPlanEntitlement.order_id == order.id))
        transaction_rows = await self.session.scalars(select(BalanceTransaction).where(BalanceTransaction.order_id == order.id))
        base = _order_to_out(order, email).model_dump()
        base["entitlements"] = [
            {
                "id": row.id,
                "plan_code": row.plan_code,
                "remaining_name_calls": row.remaining_name_calls,
                "remaining_image_calls": row.remaining_image_calls,
                "unlimited": bool(row.unlimited),
                "expires_at": row.expires_at,
                "status": row.status,
            }
            for row in entitlement_rows
        ]
        base["transactions"] = [
            {
                "id": row.id,
                "amount_yuan": yuan_from_cents(row.amount_cents),
                "balance_after_yuan": yuan_from_cents(row.balance_after_cents),
                "transaction_type": row.transaction_type,
                "description": row.description,
                "created_time": row.created_time,
            }
            for row in transaction_rows
        ]
        return AdminOrderDetailOut(**base)

    async def refund_order(self, order_id: int) -> AdminOrderDetailOut | None:
        async with self.session.begin():
            order = await self.session.scalar(
                select(PlatformOrder).where(PlatformOrder.id == order_id).with_for_update()
            )
            if not order:
                return None
            if order.status == "refunded":
                raise ValueError("订单已退款")
            if order.status != "paid":
                raise ValueError("仅支持退款已支付订单")

            wallet = await self._get_or_create_wallet_for_update(order.user_id)
            transactions = list(
                await self.session.scalars(
                    select(BalanceTransaction).where(BalanceTransaction.order_id == order.id)
                )
            )

            if order.order_type == "recharge":
                if wallet.balance_cents < order.amount_cents:
                    raise ValueError("用户可退余额不足，无法退款充值订单")
                wallet.balance_cents -= order.amount_cents
            else:
                refund_amount = abs(sum(tx.amount_cents for tx in transactions if tx.amount_cents < 0))
                if refund_amount > 0:
                    wallet.balance_cents += refund_amount

            wallet.updated_time = datetime.now()
            self.session.add(
                BalanceTransaction(
                    user_id=order.user_id,
                    order_id=order.id,
                    amount_cents=-order.amount_cents if order.order_type == "recharge" else abs(sum(tx.amount_cents for tx in transactions if tx.amount_cents < 0)),
                    balance_after_cents=wallet.balance_cents,
                    transaction_type="refund",
                    description=f"管理员退款订单 {order.order_no}",
                )
            )

            entitlement_rows = await self.session.scalars(
                select(UserPlanEntitlement).where(UserPlanEntitlement.order_id == order.id)
            )
            for entitlement in entitlement_rows:
                entitlement.status = "refunded"

            rewards = await self.session.scalars(
                select(RewardRecord).where(
                    RewardRecord.source == order.order_no,
                    RewardRecord.status == REWARD_STATUS_CREDITED,
                )
            )
            for reward in rewards:
                reward_wallet = await self._get_or_create_wallet_for_update(reward.user_id)
                reward_wallet.bonus_balance = max((reward_wallet.bonus_balance or 0) - reward.amount, 0)
                reward.status = "refunded"

            order.status = "refunded"
        return await self.get_order_detail(order_id)

    async def list_distributors(self, page: int, size: int) -> AdminPageOut:
        conditions = [UserInviteCode.is_distributor == 1]
        total = await self.session.scalar(select(func.count(UserInviteCode.id)).where(*conditions))
        rows = await self.session.execute(
            select(UserInviteCode, User, UserWallet)
            .join(User, User.id == UserInviteCode.user_id)
            .outerjoin(UserWallet, UserWallet.user_id == UserInviteCode.user_id)
            .where(*conditions)
            .order_by(UserInviteCode.created_at.desc(), UserInviteCode.id.desc())
            .offset(_offset(page, size))
            .limit(size)
        )
        items = [
            AdminDistributorOut(
                user_id=code.user_id,
                email=user.email,
                username=user.username,
                invite_code=code.invite_code,
                bonus_balance_yuan=yuan_from_cents(wallet.bonus_balance or 0) if wallet else 0,
                created_at=code.created_at,
            )
            for code, user, wallet in rows
        ]
        return AdminPageOut(items=items, page=page, size=size, total=int(total or 0))

    async def list_commissions(self, user_id: int, page: int, size: int) -> AdminPageOut:
        conditions = [RewardRecord.user_id == user_id, RewardRecord.reward_type == "commission"]
        total = await self.session.scalar(select(func.count(RewardRecord.id)).where(*conditions))
        result = await self.session.scalars(
            select(RewardRecord)
            .where(*conditions)
            .order_by(RewardRecord.created_at.desc(), RewardRecord.id.desc())
            .offset(_offset(page, size))
            .limit(size)
        )
        items = [
            AdminCommissionOut(
                id=reward.id,
                user_id=reward.user_id,
                reward_type=reward.reward_type,
                amount_yuan=yuan_from_cents(reward.amount),
                source=reward.source,
                status=reward.status,
                created_at=reward.created_at,
            )
            for reward in result
        ]
        return AdminPageOut(items=items, page=page, size=size, total=int(total or 0))

    async def invite_stats(self) -> AdminInviteStatsOut:
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        total_invites = await self.session.scalar(select(func.count(InviteRecord.id)))
        today_invites = await self.session.scalar(select(func.count(InviteRecord.id)).where(InviteRecord.created_at >= today))

        rows = await self.session.execute(
            select(
                InviteRecord.inviter_id,
                User.email,
                User.username,
                func.count(InviteRecord.id).label("invite_count"),
            )
            .join(User, User.id == InviteRecord.inviter_id)
            .group_by(InviteRecord.inviter_id, User.email, User.username)
            .order_by(func.count(InviteRecord.id).desc())
            .limit(10)
        )
        ranking: list[dict[str, Any]] = [
            {
                "user_id": inviter_id,
                "email": email,
                "username": username,
                "invite_count": int(invite_count),
            }
            for inviter_id, email, username, invite_count in rows
        ]
        return AdminInviteStatsOut(
            total_invites=int(total_invites or 0),
            today_invites=int(today_invites or 0),
            active_inviter_ranking=ranking,
        )

    async def list_feedback(self, page: int, size: int, status: str | None = None) -> AdminPageOut:
        conditions = []
        if status:
            conditions.append(CustomerFeedback.status == status)
        total = await self.session.scalar(select(func.count(CustomerFeedback.id)).where(*conditions))
        result = await self.session.scalars(
            select(CustomerFeedback)
            .where(*conditions)
            .order_by(CustomerFeedback.created_at.desc(), CustomerFeedback.id.desc())
            .offset(_offset(page, size))
            .limit(size)
        )
        return AdminPageOut(items=[_feedback_to_out(item) for item in result], page=page, size=size, total=int(total or 0))

    async def resolve_feedback(self, feedback_id: int, admin_user_id: int) -> AdminFeedbackOut | None:
        feedback = await self.session.get(CustomerFeedback, feedback_id)
        if not feedback:
            return None
        feedback.status = "resolved"
        feedback.resolved_at = datetime.now()
        feedback.resolved_by = admin_user_id
        await self.session.commit()
        await self.session.refresh(feedback)
        return _feedback_to_out(feedback)

    async def list_deletion_requests(self, page: int, size: int) -> AdminPageOut:
        conditions = [User.account_status == STATUS_PENDING_DELETION]
        total = await self.session.scalar(select(func.count(User.id)).where(*conditions))
        result = await self.session.scalars(
            select(User)
            .where(*conditions)
            .order_by(User.deletion_requested_at.asc(), User.id.asc())
            .offset(_offset(page, size))
            .limit(size)
        )
        items = [
            AdminDeletionRequestOut(
                user_id=user.id,
                email=user.email,
                username=user.username,
                account_status=user.account_status,
                deletion_requested_at=user.deletion_requested_at,
            )
            for user in result
        ]
        return AdminPageOut(items=items, page=page, size=size, total=int(total or 0))

    async def approve_deletion(self, user_id: int) -> AdminDeletionRequestOut | None:
        user = await self.session.get(User, user_id)
        if not user or user.account_status != STATUS_PENDING_DELETION:
            return None
        anonymize_user(user)
        await self.session.commit()
        return AdminDeletionRequestOut(
            user_id=user_id,
            email=user.email,
            username=user.username,
            account_status=user.account_status,
            deletion_requested_at=user.deletion_requested_at,
        )

    async def reject_deletion(self, user_id: int) -> AdminDeletionRequestOut | None:
        user = await self.session.get(User, user_id)
        if not user or user.account_status != STATUS_PENDING_DELETION:
            return None
        user.account_status = STATUS_ACTIVE
        user.deletion_requested_at = None
        await self.session.commit()
        await self.session.refresh(user)
        return AdminDeletionRequestOut(
            user_id=user.id,
            email=user.email,
            username=user.username,
            account_status=user.account_status,
            deletion_requested_at=user.deletion_requested_at,
        )

    async def _get_or_create_wallet_for_update(self, user_id: int) -> UserWallet:
        wallet = await self.session.scalar(
            select(UserWallet).where(UserWallet.user_id == user_id).with_for_update()
        )
        if wallet:
            return wallet
        wallet = UserWallet(user_id=user_id, balance_cents=0, bonus_balance=0)
        self.session.add(wallet)
        await self.session.flush()
        return wallet
