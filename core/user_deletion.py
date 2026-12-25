from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User


DELETE_GRACE_DAYS = 7
STATUS_ACTIVE = "active"
STATUS_DISABLED = "disabled"
STATUS_PENDING_DELETION = "pending_deletion"
STATUS_DELETED = "deleted"


def deletion_deadline(requested_at: datetime) -> datetime:
    return requested_at + timedelta(days=DELETE_GRACE_DAYS)


def is_deletion_due(user: User, now: datetime | None = None) -> bool:
    if user.account_status != STATUS_PENDING_DELETION or not user.deletion_requested_at:
        return False
    return (now or datetime.now()) >= deletion_deadline(user.deletion_requested_at)


def anonymize_user(user: User) -> None:
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    user.email = f"deleted_user_{user.id}_{stamp}@deleted.local"
    user.username = f"deleted_user_{user.id}"
    user._password = ""
    user.account_status = STATUS_DELETED


async def cleanup_due_deletions(session: AsyncSession) -> int:
    cutoff = datetime.now() - timedelta(days=DELETE_GRACE_DAYS)
    result = await session.scalars(
        select(User).where(
            User.account_status == STATUS_PENDING_DELETION,
            User.deletion_requested_at <= cutoff,
        )
    )
    users = list(result)
    for user in users:
        anonymize_user(user)
    if users:
        await session.commit()
    else:
        await session.rollback()
    return len(users)
