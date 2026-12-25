from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class DeleteRequestIn(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=4, max_length=6)
    password: str = Field(..., min_length=4, max_length=50)


class ConfirmDeleteIn(BaseModel):
    user_id: int = Field(..., gt=0)


class AccountStatusOut(BaseModel):
    user_id: int
    account_status: str
    deletion_requested_at: datetime | None = None
    message: str
