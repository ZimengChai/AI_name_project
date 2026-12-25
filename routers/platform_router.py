import settings
from os import getenv
from urllib.parse import quote, urlencode
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth import AuthHandler
from core.platform_plans import PLAN_CATALOG, yuan_from_cents
from dependencies import get_current_user_id, get_session
from repository.invite_repo import GrowthRepository
from repository.platform_repo import PlatformRepository, order_to_out
from schemas.platform_schemas import (
    DistributorProfileOut,
    EntitlementOut,
    InviteCodeOut,
    PlatformDashboardOut,
    PlatformPlanOut,
    PurchasePlanIn,
    RechargeIn,
)


auth_handler = AuthHandler()
router = APIRouter(prefix="/platform", tags=["B端开放平台"])


def _plan_out_list() -> list[PlatformPlanOut]:
    return [
        PlatformPlanOut(
            code=plan.code,
            name=plan.name,
            price_yuan=yuan_from_cents(plan.price_cents),
            name_limit=plan.name_limit,
            analysis_level=plan.analysis_level,
            includes_image=plan.includes_image,
            unlimited=plan.unlimited,
            duration_days=plan.duration_days,
        )
        for plan in PLAN_CATALOG.values()
    ]


@router.get("/plans", response_model=list[PlatformPlanOut])
async def list_platform_plans():
    return _plan_out_list()


@router.get("/dashboard", response_model=PlatformDashboardOut)
async def platform_dashboard(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    repo = PlatformRepository(session)
    wallet = await repo.get_or_create_wallet(int(user_id))
    active_entitlements = await repo.list_active_entitlements(int(user_id))
    free_used = await repo.count_free_text_name_used(int(user_id))
    free_quota = await repo.free_text_name_quota(int(user_id))
    total_calls = await repo.count_total_api_calls(int(user_id))
    recent_orders = await repo.list_recent_orders(int(user_id))

    return {
        "user_id": int(user_id),
        "test_mode": settings.test_mode,
        "balance_yuan": yuan_from_cents(wallet.balance_cents),
        "bonus_balance_yuan": yuan_from_cents(wallet.bonus_balance or 0),
        "plans": _plan_out_list(),
        "active_entitlements": [
            EntitlementOut(
                id=item.id,
                plan_code=item.plan_code,
                remaining_name_calls=item.remaining_name_calls,
                remaining_image_calls=item.remaining_image_calls,
                unlimited=bool(item.unlimited),
                expires_at=item.expires_at,
                status=item.status,
            )
            for item in active_entitlements
        ],
        "usage": {
            "free_text_name_used": free_used,
            "free_text_name_remaining": max(free_quota - free_used, 0),
            "total_api_calls": total_calls,
        },
        "recent_orders": [order_to_out(order) for order in recent_orders],
    }


@router.post("/recharge")
async def recharge_wallet(
    data: RechargeIn,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    if not settings.test_mode:
        raise HTTPException(status_code=501, detail="正式支付流程尚未接入")

    repo = PlatformRepository(session)
    if data.plan_code:
        if data.plan_code == "distributor_premium":
            distributor_code = await GrowthRepository(session).get_distributor_code(int(user_id))
            if distributor_code:
                raise HTTPException(status_code=400, detail="您已经是推广员，无需重复购买")
        order = await repo.purchase_plan_paid(int(user_id), data.plan_code)
        return {"order": order_to_out(order), "message": "测试模式购买成功，套餐权益已生效"}

    amount_cents = int(round(data.amount_yuan * 100))
    order = await repo.recharge_paid(int(user_id), amount_cents)
    return {"order": order_to_out(order), "message": "测试模式充值成功"}


@router.post("/packages/purchase")
async def purchase_package(
    data: PurchasePlanIn,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    if not settings.test_mode:
        raise HTTPException(status_code=501, detail="正式支付流程尚未接入")
    if data.plan_code not in PLAN_CATALOG:
        raise HTTPException(status_code=400, detail="套餐不存在")
    if data.plan_code == "distributor_premium":
        distributor_code = await GrowthRepository(session).get_distributor_code(int(user_id))
        if distributor_code:
            raise HTTPException(status_code=400, detail="您已经是推广员，无需重复购买")

    repo = PlatformRepository(session)
    order = await repo.purchase_plan_paid(int(user_id), data.plan_code)
    return {"order": order_to_out(order), "message": "测试模式购买成功，套餐权益已生效"}


@router.get("/invite-code", response_model=InviteCodeOut)
async def invite_code_profile(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    code_row = await GrowthRepository(session).get_or_create_invite_code(int(user_id))
    return {
        "user_id": int(user_id),
        "invite_code": code_row.invite_code,
        "is_distributor": bool(code_row.is_distributor),
    }


@router.get("/distribution/profile", response_model=DistributorProfileOut)
async def distributor_profile(
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    growth_repo = GrowthRepository(session)
    code_row = await growth_repo.get_distributor_code(int(user_id))
    if not code_row:
        raise HTTPException(status_code=403, detail="请先购买推广员尊享套餐，升级为分销商")

    wallet = await PlatformRepository(session).get_or_create_wallet(int(user_id))
    register_url = getenv("PROMOTION_REGISTER_URL", "http://127.0.0.1:8000/register")
    separator = "&" if "?" in register_url else "?"
    promotion_link = f"{register_url}{separator}{urlencode({'invite_code': code_row.invite_code})}"
    qr_code_url = (
        "https://api.qrserver.com/v1/create-qr-code/"
        f"?size=240x240&data={quote(promotion_link, safe='')}"
    )
    return {
        "user_id": int(user_id),
        "is_distributor": True,
        "invite_code": code_row.invite_code,
        "promotion_link": promotion_link,
        "qr_code_url": qr_code_url,
        "bonus_balance_yuan": yuan_from_cents(wallet.bonus_balance or 0),
    }
