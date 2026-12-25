from fastapi import APIRouter, Depends

from core.auth import AuthHandler
from core.domain_provider import check_domain_matrix
from schemas.domain_schemas import DomainCheckIn, DomainCheckOut


auth_handler = AuthHandler()
router = APIRouter(prefix="/domains", tags=["domains"])


@router.post("/check", response_model=DomainCheckOut)
async def check_domains(
    data: DomainCheckIn,
    user_id: int = Depends(auth_handler.auth_access_dependency),
):
    return await check_domain_matrix(data.name, data.tlds)
