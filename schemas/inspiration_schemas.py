from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


CategoryLiteral = Literal["人名", "企业名", "宠物名"]


class InspirationCandidateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80, description="候选名字")
    reference: str | None = Field("", description="来源或出处")
    moral: str | None = Field("", description="寓意说明")


class InspirationWorkCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100, description="作品标题")
    category: CategoryLiteral = Field(..., description="起名分类")
    description: str | None = Field("", description="发布说明")
    candidates: list[InspirationCandidateCreate] = Field(..., description="候选名字列表")

    @model_validator(mode="after")
    def validate_candidates(self):
        if len(self.candidates) < 2:
            raise ValueError("至少需要发布 2 个候选名字，才适合投票")
        if len(self.candidates) > 10:
            raise ValueError("一次最多发布 10 个候选名字")
        return self


class InspirationVoteCreate(BaseModel):
    candidate_id: int = Field(..., gt=0, description="要投票的候选名字ID")


class InspirationCandidateOut(BaseModel):
    id: int
    name: str
    reference: str | None
    moral: str | None
    vote_count: int


class InspirationWorkOut(BaseModel):
    id: int
    user_id: int
    title: str
    category: str
    description: str | None
    created_time: datetime
    total_votes: int
    my_vote_candidate_id: int | None
    candidates: list[InspirationCandidateOut]


class InspirationWorkListOut(BaseModel):
    works: list[InspirationWorkOut]
