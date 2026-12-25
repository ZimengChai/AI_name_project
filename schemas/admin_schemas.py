from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AdminResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Any = None


class AdminPageOut(BaseModel):
    items: list[Any]
    page: int
    size: int
    total: int


class AdminUserOut(BaseModel):
    id: int
    email: str
    username: str
    account_status: str
    is_admin: bool
    deletion_requested_at: datetime | None = None


class AdminUserDetailOut(AdminUserOut):
    invite_code: str | None = None
    is_distributor: bool = False
    balance_yuan: float = 0
    bonus_balance_yuan: float = 0
    total_orders: int = 0
    total_api_calls: int = 0


class AdminUserStatusIn(BaseModel):
    status: Literal["active", "disabled"] = Field(..., description="active 启用账号，disabled 禁用账号")


class AdminInviteRecordOut(BaseModel):
    id: int
    inviter_id: int
    invitee_id: int
    invitee_email: str | None = None
    invitee_username: str | None = None
    invite_code: str
    is_distributor: bool
    created_at: datetime


class AdminOrderOut(BaseModel):
    id: int
    order_no: str
    user_id: int
    user_email: str | None = None
    order_type: str
    plan_code: str | None = None
    amount_yuan: float
    status: str
    payment_channel: str | None = None
    created_time: datetime
    paid_time: datetime | None = None


class AdminOrderDetailOut(AdminOrderOut):
    entitlements: list[dict[str, Any]] = Field(default_factory=list)
    transactions: list[dict[str, Any]] = Field(default_factory=list)


class AdminDistributorOut(BaseModel):
    user_id: int
    email: str
    username: str
    invite_code: str
    bonus_balance_yuan: float
    created_at: datetime


class AdminCommissionOut(BaseModel):
    id: int
    user_id: int
    reward_type: str
    amount_yuan: float
    source: str
    status: str
    created_at: datetime


class AdminInviteStatsOut(BaseModel):
    total_invites: int
    today_invites: int
    active_inviter_ranking: list[dict[str, Any]]


class AdminFeedbackOut(BaseModel):
    id: int
    user_id: int
    content: str
    images: list[str] | None
    status: str
    created_at: datetime
    resolved_at: datetime | None = None
    resolved_by: int | None = None


class AdminDeletionRequestOut(BaseModel):
    user_id: int
    email: str
    username: str
    account_status: str
    deletion_requested_at: datetime | None = None
