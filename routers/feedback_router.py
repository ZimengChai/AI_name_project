from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_current_user_id, get_session
from models.feedback import CustomerFeedback
from schemas.feedback_schemas import FeedbackOut, FeedbackSubmitIn


router = APIRouter(prefix="/feedback", tags=["客服反馈"])


def feedback_to_out(feedback: CustomerFeedback) -> FeedbackOut:
    return FeedbackOut(
        id=feedback.id,
        user_id=feedback.user_id,
        content=feedback.content,
        images=feedback.images,
        status=feedback.status,
        created_at=feedback.created_at,
        resolved_at=feedback.resolved_at,
        resolved_by=feedback.resolved_by,
    )


@router.post("/submit", response_model=FeedbackOut)
async def submit_feedback(
    data: FeedbackSubmitIn,
    session: AsyncSession = Depends(get_session),
    user_id: int = Depends(get_current_user_id),
):
    feedback = CustomerFeedback(
        user_id=int(user_id),
        content=data.content,
        images=data.images,
        status="pending",
    )
    session.add(feedback)
    await session.commit()
    await session.refresh(feedback)
    return feedback_to_out(feedback)
