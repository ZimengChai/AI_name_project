from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth import AuthHandler
from core.platform_billing import authorize_platform_call
from core.visual_provider import build_visual_package
from dependencies import get_current_user_id, get_session
from schemas.visual_schemas import VisualGenerateIn, VisualGenerateOut


auth_handler = AuthHandler()
router = APIRouter(prefix="/visuals", tags=["visuals"])


@router.post("/generate", response_model=VisualGenerateOut)
async def generate_visuals(
    data: VisualGenerateIn,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    await authorize_platform_call(
        session=session,
        user_id=int(user_id),
        call_type="image",
        endpoint="/visuals/generate",
        request_summary=f"{data.name}:{data.style}",
    )
    return build_visual_package(data.name, data.style)
