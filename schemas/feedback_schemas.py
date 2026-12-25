from datetime import datetime

from pydantic import BaseModel, Field


class FeedbackSubmitIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    images: list[str] | None = Field(default=None, description="图片 URL 或已上传后的图片地址")


class FeedbackOut(BaseModel):
    id: int
    user_id: int
    content: str
    images: list[str] | None
    status: str
    created_at: datetime
    resolved_at: datetime | None = None
    resolved_by: int | None = None


class FeedbackListOut(BaseModel):
    feedbacks: list[FeedbackOut]


class FeedbackResolveIn(BaseModel):
    feedback_id: int = Field(..., gt=0)
