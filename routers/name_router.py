from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.platform_billing import authorize_platform_call, plan_generation_options
from core.workflow import generate_naming_v2, feedback_name
from dependencies import get_current_user_id, get_session
from schemas.name_schemas import NameOut, NameIn, FeedbackSchema
from core.auth import AuthHandler
from schemas.name_schemas import NameOutSchemaWithThreadOut

auth_handler = AuthHandler()
router = APIRouter(prefix="/names",tags=["names"])

#检查token令牌,如果过期或者不合法就拒绝
#user_id:int=Depends(auth_handler.auth_access_dependency)用户登录校验,如果没有登陆无法访问
# @router.post("/get_names",response_model=NameOut)
# async def get_names(names:NameIn,user_id:int=Depends(auth_handler.auth_access_dependency)) :
#     result=await generate_naming(names)
#     names_list = result.get("names") if result else []
#     return NameOut(names=names_list)


@router.post("/generate", response_model=NameOutSchemaWithThreadOut)
async def take_names_first_time(
    name_info: NameIn,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id)
):
    plan_code = await authorize_platform_call(
        session=session,
        user_id=int(user_id),
        call_type="text_name",
        endpoint="/names/generate",
        request_summary=f"{name_info.category}:{name_info.other}",
    )
    result_count, analysis_level = plan_generation_options(plan_code)
    name_info = name_info.model_copy(
        update={
            "result_count": result_count,
            "analysis_level": analysis_level,
        }
    )
    # user_id 是用户创建数据库表的时候用户，当时创用id指定表明，现在查应该用相同的名字才可以
    result = await generate_naming_v2(name_info, str(user_id))
    return NameOutSchemaWithThreadOut(
        thread_id=result["thread_id"],
        names=result["names"]["names"]
    )


@router.post("/feedback", response_model=NameOutSchemaWithThreadOut)
async def take_names_feedback(
    data: FeedbackSchema,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id)
):
    plan_code = await authorize_platform_call(
        session=session,
        user_id=int(user_id),
        call_type="text_name",
        endpoint="/names/feedback",
        request_summary=f"{data.category}:{data.feedback}",
    )
    result_count, analysis_level = plan_generation_options(plan_code)
    result = await feedback_name(data, str(user_id), result_count=result_count, analysis_level=analysis_level)
    return NameOutSchemaWithThreadOut(
        thread_id=result["thread_id"],
        names=result["data"]["names"]
    )
