from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PlatformPlanOut(BaseModel):
    code: str
    name: str
    price_yuan: float
    name_limit: int
    analysis_level: str
    includes_image: bool
    unlimited: bool
    duration_days: int | None


class RechargeIn(BaseModel):
    amount_yuan: float = Field(..., gt=0, description="充值金额，测试模式下直接到账")
    plan_code: Literal["basic_once", "selected", "vip_custom", "monthly", "distributor_premium"] | None = Field(
        None,
        description="可选：传入套餐编码时，测试模式下直接购买该套餐",
    )


class PurchasePlanIn(BaseModel):
    plan_code: Literal["basic_once", "selected", "vip_custom", "monthly", "distributor_premium"]


class PlatformOrderOut(BaseModel):
    order_no: str
    order_type: str
    plan_code: str | None
    amount_yuan: float
    status: str
    payment_channel: str | None
    paid_time: datetime | None


class EntitlementOut(BaseModel):
    id: int
    plan_code: str
    remaining_name_calls: int | None
    remaining_image_calls: int | None
    unlimited: bool
    expires_at: datetime | None
    status: str


class UsageSummaryOut(BaseModel):
    free_text_name_used: int
    free_text_name_remaining: int
    total_api_calls: int


class PlatformDashboardOut(BaseModel):
    user_id: int
    test_mode: bool
    balance_yuan: float
    bonus_balance_yuan: float
    plans: list[PlatformPlanOut]
    active_entitlements: list[EntitlementOut]
    usage: UsageSummaryOut
    recent_orders: list[PlatformOrderOut]


class DistributorProfileOut(BaseModel):
    user_id: int
    is_distributor: bool
    invite_code: str
    promotion_link: str
    qr_code_url: str
    bonus_balance_yuan: float


class InviteCodeOut(BaseModel):
    user_id: int
    invite_code: str
    is_distributor: bool
