import os

from sqlalchemy import select

from core.user_deletion import STATUS_ACTIVE
from models import AsyncSessionFactory
from models.user import User
from repository.invite_repo import GrowthRepository


ADMIN_EMAIL = "admin@ainame.com"
ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "change-me-admin-password")
ADMIN_USERNAME = "管理员"


async def ensure_default_admin() -> None:
    async with AsyncSessionFactory() as session:
        async with session.begin():
            admin = await session.scalar(select(User).where(User.email == ADMIN_EMAIL))
            if admin:
                admin.username = ADMIN_USERNAME
                admin.is_admin = 1
                admin.account_status = STATUS_ACTIVE
                admin.deletion_requested_at = None
                await GrowthRepository(session).get_or_create_invite_code(admin.id)
                return

            admin = User(
                email=ADMIN_EMAIL,
                username=ADMIN_USERNAME,
                password=ADMIN_PASSWORD,
                is_admin=1,
                account_status=STATUS_ACTIVE,
            )
            session.add(admin)
            await session.flush()
            await GrowthRepository(session).get_or_create_invite_code(admin.id)
