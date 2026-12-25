from random import choices
from string import ascii_uppercase, digits

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio.session import AsyncSession

from models.invite import InviteRecord, RewardRecord, UserInviteCode
from models.platform import PlatformOrder, UserWallet


INVITE_REWARD_CALLS = 2
REWARD_STATUS_CREDITED = "已到账"


class GrowthRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_invite_code(self, user_id: int) -> UserInviteCode:
        code_row = await self.session.scalar(
            select(UserInviteCode).where(UserInviteCode.user_id == user_id)
        )
        if code_row:
            return code_row

        for _ in range(10):
            invite_code = self._build_invite_code()
            exists_code = await self.session.scalar(
                select(UserInviteCode.id).where(UserInviteCode.invite_code == invite_code)
            )
            if exists_code:
                continue
            code_row = UserInviteCode(user_id=user_id, invite_code=invite_code, is_distributor=0)
            self.session.add(code_row)
            await self.session.flush()
            return code_row

        raise RuntimeError("邀请码生成失败，请稍后重试")

    async def get_invite_code(self, invite_code: str) -> UserInviteCode | None:
        normalized_code = invite_code.strip().upper()
        return await self.session.scalar(
            select(UserInviteCode).where(UserInviteCode.invite_code == normalized_code)
        )

    async def bind_invite_on_register(self, invitee_id: int, invite_code: str | None) -> InviteRecord | None:
        if not invite_code:
            return None

        code_row = await self.get_invite_code(invite_code)
        if not code_row:
            raise ValueError("邀请码不存在")
        if code_row.user_id == invitee_id:
            raise ValueError("不能填写自己的邀请码")

        exists_record = await self.session.scalar(
            select(InviteRecord.id).where(InviteRecord.invitee_id == invitee_id)
        )
        if exists_record:
            raise ValueError("该用户已经绑定过邀请关系")

        record = InviteRecord(
            inviter_id=code_row.user_id,
            invitee_id=invitee_id,
            invite_code=code_row.invite_code,
            is_distributor=1 if code_row.is_distributor else 0,
        )
        self.session.add(record)
        await self._credit_invite_rewards(record)
        await self.session.flush()
        return record

    async def upgrade_to_distributor(self, user_id: int) -> UserInviteCode:
        code_row = await self.get_or_create_invite_code(user_id)
        code_row.is_distributor = 1
        await self.session.flush()
        return code_row

    async def get_distributor_code(self, user_id: int) -> UserInviteCode | None:
        return await self.session.scalar(
            select(UserInviteCode).where(
                UserInviteCode.user_id == user_id,
                UserInviteCode.is_distributor == 1,
            )
        )

    async def count_invite_bonus_calls(self, user_id: int) -> int:
        amount = await self.session.scalar(
            select(func.coalesce(func.sum(RewardRecord.amount), 0)).where(
                RewardRecord.user_id == user_id,
                RewardRecord.reward_type == "invite",
                RewardRecord.status == REWARD_STATUS_CREDITED,
            )
        )
        return int(amount or 0)

    async def award_commission_if_eligible(self, order: PlatformOrder) -> RewardRecord | None:
        if order.order_type not in {"recharge", "package"} or order.amount_cents <= 0:
            return None

        invite_record = await self.session.scalar(
            select(InviteRecord).where(
                InviteRecord.invitee_id == order.user_id,
                InviteRecord.is_distributor == 1,
            )
        )
        if not invite_record:
            return None

        paid_order_count = await self.session.scalar(
            select(func.count(PlatformOrder.id)).where(
                PlatformOrder.user_id == order.user_id,
                PlatformOrder.status == "paid",
                PlatformOrder.order_type.in_(["recharge", "package"]),
            )
        )
        if int(paid_order_count or 0) != 1:
            return None

        commission = int(order.amount_cents * 0.1)
        if commission <= 0:
            return None

        wallet = await self.session.scalar(
            select(UserWallet).where(UserWallet.user_id == invite_record.inviter_id).with_for_update()
        )
        if not wallet:
            wallet = UserWallet(user_id=invite_record.inviter_id, balance_cents=0, bonus_balance=0)
            self.session.add(wallet)
            await self.session.flush()

        wallet.bonus_balance = (wallet.bonus_balance or 0) + commission
        reward = RewardRecord(
            user_id=invite_record.inviter_id,
            reward_type="commission",
            amount=commission,
            source=order.order_no,
            status=REWARD_STATUS_CREDITED,
        )
        self.session.add(reward)
        return reward

    async def _credit_invite_rewards(self, record: InviteRecord) -> None:
        for user_id in (record.inviter_id, record.invitee_id):
            self.session.add(
                RewardRecord(
                    user_id=user_id,
                    reward_type="invite",
                    amount=INVITE_REWARD_CALLS,
                    source=record.invite_code,
                    status=REWARD_STATUS_CREDITED,
                )
            )

    @staticmethod
    def _build_invite_code() -> str:
        alphabet = ascii_uppercase + digits
        return "AI" + "".join(choices(alphabet, k=8))
