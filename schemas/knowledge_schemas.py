from typing import Any

from pydantic import BaseModel, Field


class KnowledgeUploadOut(BaseModel):
    result: str
    task_id: str
    filename: str
    status: str
    message: str


class KnowledgeTaskOut(BaseModel):
    task_id: str
    user_id: int
    filename: str
    file_path: str
    status: str
    message: str | None = None
    chunks: int | None = None
    error: str | None = None
    created_at: str
    updated_at: str


class KnowledgeSearchIn(BaseModel):
    query: str = Field(..., min_length=1, description="需要在企业知识库中检索的问题或关键词")
    k: int = Field(2, ge=1, le=10, description="返回片段数量")


class KnowledgeSearchItem(BaseModel):
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeSearchOut(BaseModel):
    query: str
    results: list[KnowledgeSearchItem]
