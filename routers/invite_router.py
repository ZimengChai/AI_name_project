from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.platform_plans import yuan_from_cents
from dependencies import get_current_user_id, get_session
from models.invite import InviteRecord, RewardRecord
from models.platform import ApiUsageRecord, UserWallet
from models.user import User
from repository.invite_repo import GrowthRepository, REWARD_STATUS_CREDITED


invite_router = APIRouter(prefix="/invite", tags=["邀请"])
distributor_router = APIRouter(prefix="/distributor", tags=["分销"])


@invite_router.get("/my-code")
async def my_invite_code(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    code_row = await GrowthRepository(session).get_or_create_invite_code(int(user_id))
    return {
        "user_id": int(user_id),
        "invite_code": code_row.invite_code,
        "is_distributor": bool(code_row.is_distributor),
    }


@invite_router.get("/stats")
async def my_invite_stats(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    invitee = User
    rows = await session.execute(
        select(InviteRecord, invitee.email)
        .outerjoin(invitee, invitee.id == InviteRecord.invitee_id)
        .where(InviteRecord.inviter_id == int(user_id))
        .order_by(InviteRecord.created_at.desc(), InviteRecord.id.desc())
    )

    records = []
    for record, invitee_email in rows:
        has_named = await session.scalar(
            select(func.count(ApiUsageRecord.id)).where(
                ApiUsageRecord.user_id == record.invitee_id,
                ApiUsageRecord.call_type == "text_name",
            )
        )
        records.append(
            {
                "invitee_id": record.invitee_id,
                "invitee_email": invitee_email,
                "created_at": record.created_at,
                "status": "已起名" if int(has_named or 0) > 0 else "已注册",
            }
        )

    total_reward_calls = await session.scalar(
        select(func.coalesce(func.sum(RewardRecord.amount), 0)).where(
            RewardRecord.user_id == int(user_id),
            RewardRecord.reward_type == "invite",
            RewardRecord.status == REWARD_STATUS_CREDITED,
        )
    )

    return {
        "total_invites": len(records),
        "total_reward_calls": int(total_reward_calls or 0),
        "records": records,
    }


@distributor_router.get("/commission")
async def my_commission(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    distributor_code = await GrowthRepository(session).get_distributor_code(int(user_id))
    if not distributor_code:
        raise HTTPException(status_code=403, detail="请先购买推广员尊享套餐，升级为分销商")

    wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == int(user_id)))
    rewards = await session.scalars(
        select(RewardRecord)
        .where(
            RewardRecord.user_id == int(user_id),
            RewardRecord.reward_type == "commission",
        )
        .order_by(RewardRecord.created_at.desc(), RewardRecord.id.desc())
    )
    items = [
        {
            "id": reward.id,
            "source": reward.source,
            "amount_yuan": yuan_from_cents(reward.amount),
            "created_at": reward.created_at,
            "status": reward.status,
        }
        for reward in rewards
    ]
    total_commission_yuan = sum(item["amount_yuan"] for item in items if item["status"] == REWARD_STATUS_CREDITED)

    return {
        "is_distributor": True,
        "invite_code": distributor_code.invite_code,
        "total_commission_yuan": total_commission_yuan,
        "bonus_balance_yuan": yuan_from_cents(wallet.bonus_balance or 0) if wallet else 0,
        "items": items,
    }
