from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio.client import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.redisconfig import get_redis_client
from core.user_deletion import (
    STATUS_ACTIVE,
    STATUS_DELETED,
    STATUS_PENDING_DELETION,
    anonymize_user,
    cleanup_due_deletions,
    is_deletion_due,
)
from dependencies import get_current_user_id, get_session
from models.user import User
from schemas.account_schemas import AccountStatusOut, DeleteRequestIn


router = APIRouter(prefix="/user", tags=["账户注销"])


@router.post("/delete-request", response_model=AccountStatusOut)
async def delete_request(
    data: DeleteRequestIn,
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis_client),
    user_id: int = Depends(get_current_user_id),
):
    await cleanup_due_deletions(session)
    user = await session.scalar(select(User).where(User.id == int(user_id)))
    if not user or user.account_status == STATUS_DELETED:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.email != data.email:
        raise HTTPException(status_code=400, detail="邮箱与当前登录账户不一致")
    if not user.check_password(data.password):
        raise HTTPException(status_code=400, detail="登录密码错误")

    email_code = await redis.get(data.email)
    if (not email_code) or email_code != data.code:
        raise HTTPException(status_code=400, detail="验证码错误或者已过期")

    now = datetime.now()
    user.account_status = STATUS_PENDING_DELETION
    user.deletion_requested_at = now
    await session.commit()
    await redis.delete(data.email)
    return {
        "user_id": user.id,
        "account_status": user.account_status,
        "deletion_requested_at": user.deletion_requested_at,
        "message": "注销申请已提交，7 天内可登录并取消注销",
    }


@router.post("/cancel-delete", response_model=AccountStatusOut)
async def cancel_delete(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    await cleanup_due_deletions(session)
    user = await session.scalar(select(User).where(User.id == int(user_id)))
    if not user or user.account_status == STATUS_DELETED:
        raise HTTPException(status_code=400, detail="账户已注销，无法取消")
    if user.account_status != STATUS_PENDING_DELETION:
        raise HTTPException(status_code=400, detail="当前账户没有待注销申请")
    if is_deletion_due(user):
        anonymize_user(user)
        await session.commit()
        raise HTTPException(status_code=400, detail="已超过 7 天可取消期限，账户已清理")

    user.account_status = STATUS_ACTIVE
    user.deletion_requested_at = None
    await session.commit()
    return {
        "user_id": user.id,
        "account_status": user.account_status,
        "deletion_requested_at": user.deletion_requested_at,
        "message": "注销申请已取消",
    }
