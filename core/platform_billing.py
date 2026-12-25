from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.platform_plans import PLAN_CATALOG
from repository.platform_repo import PlatformRepository


async def authorize_platform_call(
    session: AsyncSession,
    user_id: int,
    call_type: str,
    endpoint: str,
    request_summary: str | None = None,
) -> str | None:
    repo = PlatformRepository(session)
    billing_type, plan_code = await repo.authorize_and_record_call(
        user_id=user_id,
        call_type=call_type,
        endpoint=endpoint,
        request_summary=request_summary,
    )
    if billing_type == "denied":
        if call_type == "image":
            raise HTTPException(status_code=402, detail="AI 图片生成不支持免费次数，请先购买 VIP 定制或超值月卡")
        raise HTTPException(status_code=402, detail="免费次数已用完，请先购买套餐")
    return plan_code


def plan_generation_options(plan_code: str | None) -> tuple[int, str]:
    if not plan_code:
        return 1, "basic"
    plan = PLAN_CATALOG.get(plan_code)
    if not plan:
        return 1, "basic"
    return plan.name_limit, plan.analysis_level
