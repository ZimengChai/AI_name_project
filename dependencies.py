from fastapi import Depends, HTTPException
from fastapi_mail import FastMail
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth import AuthHandler
from core.mailtools import create_mail_instance
from core.user_deletion import STATUS_DELETED, STATUS_DISABLED
from models import AsyncSessionFactory
from models.user import User


async def get_mail():
    return create_mail_instance()


async def get_session():
    session = AsyncSessionFactory()
    try:
        yield session
    finally:
        await session.close()


auth_handler = AuthHandler()


async def get_current_user_id(
    user_id: int = Depends(auth_handler.auth_access_dependency),
    session: AsyncSession = Depends(get_session),
):
    current_user_id = int(user_id)
    user = await session.scalar(select(User).where(User.id == current_user_id))
    account_status = user.account_status if user else None
    await session.rollback()
    if not user or account_status in {STATUS_DELETED, STATUS_DISABLED}:
        raise HTTPException(status_code=401, detail="登录状态已失效，请重新登录")
    return current_user_id


async def get_current_user(
    user_id: int = Depends(auth_handler.auth_access_dependency),
    session: AsyncSession = Depends(get_session),
) -> User:
    current_user_id = int(user_id)
    user = await session.scalar(select(User).where(User.id == current_user_id))
    if not user or user.account_status in {STATUS_DELETED, STATUS_DISABLED}:
        raise HTTPException(status_code=401, detail="登录状态已失效，请重新登录")
    return user


async def get_admin_user_id(
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_session),
) -> int:
    is_admin = await session.scalar(select(User.is_admin).where(User.id == int(user_id)))
    await session.rollback()
    if not is_admin:
        raise HTTPException(status_code=403, detail="仅管理员可操作")
    return int(user_id)
