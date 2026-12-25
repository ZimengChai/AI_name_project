from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_admin_user_id, get_session
from repository.admin_repo import AdminRepository
from schemas.admin_schemas import AdminResponse, AdminUserStatusIn


router = APIRouter(prefix="/admin", tags=["管理员端"])


def ok(data=None, message: str = "success") -> AdminResponse:
    return AdminResponse(code=0, message=message, data=data)


def paging_params(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
) -> tuple[int, int]:
    return page, size


@router.get("/users", response_model=AdminResponse)
async def list_users(
    email: str | None = Query(None),
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_users(page=page, size=size, email=email)
    return ok(data)


@router.get("/users/{user_id}/invites", response_model=AdminResponse)
async def list_user_invites(
    user_id: int,
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_user_invites(user_id=user_id, page=page, size=size)
    return ok(data)


@router.get("/users/{user_id}", response_model=AdminResponse)
async def get_user_detail(
    user_id: int,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    data = await AdminRepository(session).get_user_detail(user_id)
    if not data:
        raise HTTPException(status_code=404, detail="用户不存在")
    return ok(data)


@router.put("/users/{user_id}/status", response_model=AdminResponse)
async def update_user_status(
    user_id: int,
    data: AdminUserStatusIn,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    if user_id == admin_user_id and data.status == "disabled":
        raise HTTPException(status_code=400, detail="不能禁用当前管理员账号")
    result = await AdminRepository(session).update_user_status(user_id, data.status)
    if not result:
        raise HTTPException(status_code=404, detail="用户不存在或已注销")
    return ok(result, message="用户状态已更新")


@router.get("/orders", response_model=AdminResponse)
async def list_orders(
    user_id: int | None = Query(None, gt=0),
    user_email: str | None = Query(None),
    status: str | None = Query(None),
    start_time: datetime | None = Query(None),
    end_time: datetime | None = Query(None),
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_orders(
        page=page,
        size=size,
        user_id=user_id,
        user_email=user_email,
        status=status,
        start_time=start_time,
        end_time=end_time,
    )
    return ok(data)


@router.put("/orders/{order_id}/refund", response_model=AdminResponse)
async def refund_order(
    order_id: int,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    try:
        data = await AdminRepository(session).refund_order(order_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not data:
        raise HTTPException(status_code=404, detail="订单不存在")
    return ok(data, message="订单已退款")


@router.get("/orders/{order_id}", response_model=AdminResponse)
async def get_order_detail(
    order_id: int,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    data = await AdminRepository(session).get_order_detail(order_id)
    if not data:
        raise HTTPException(status_code=404, detail="订单不存在")
    return ok(data)


@router.get("/distributors", response_model=AdminResponse)
async def list_distributors(
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_distributors(page=page, size=size)
    return ok(data)


@router.get("/distributors/{user_id}/commission", response_model=AdminResponse)
async def list_distributor_commission(
    user_id: int,
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_commissions(user_id=user_id, page=page, size=size)
    return ok(data)


@router.get("/invites/stats", response_model=AdminResponse)
async def invite_stats(
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    data = await AdminRepository(session).invite_stats()
    return ok(data)


@router.get("/feedback", response_model=AdminResponse)
async def list_feedback(
    status: Literal["pending", "resolved"] | None = Query(None),
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_feedback(page=page, size=size, status=status)
    return ok(data)


@router.put("/feedback/{feedback_id}/resolve", response_model=AdminResponse)
async def resolve_feedback(
    feedback_id: int,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    data = await AdminRepository(session).resolve_feedback(feedback_id, int(admin_user_id))
    if not data:
        raise HTTPException(status_code=404, detail="反馈不存在")
    return ok(data, message="反馈已处理")


@router.get("/deletion-requests", response_model=AdminResponse)
async def list_deletion_requests(
    paging: tuple[int, int] = Depends(paging_params),
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    page, size = paging
    data = await AdminRepository(session).list_deletion_requests(page=page, size=size)
    return ok(data)


@router.put("/deletion-requests/{user_id}/approve", response_model=AdminResponse)
async def approve_deletion_request(
    user_id: int,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    data = await AdminRepository(session).approve_deletion(user_id)
    if not data:
        raise HTTPException(status_code=404, detail="待处理注销请求不存在")
    return ok(data, message="注销请求已通过")


@router.put("/deletion-requests/{user_id}/reject", response_model=AdminResponse)
async def reject_deletion_request(
    user_id: int,
    session: AsyncSession = Depends(get_session),
    admin_user_id: int = Depends(get_admin_user_id),
):
    data = await AdminRepository(session).reject_deletion(user_id)
    if not data:
        raise HTTPException(status_code=404, detail="待处理注销请求不存在")
    return ok(data, message="注销请求已拒绝")
