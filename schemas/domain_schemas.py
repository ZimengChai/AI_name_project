from typing import Literal

from pydantic import BaseModel, Field


SupportedTld = Literal["com", "cn", "ai"]


class DomainCheckIn(BaseModel):
    name: str = Field(..., min_length=1, description="需要校验数字资产的中文名或品牌名")
    tlds: list[SupportedTld] = Field(default_factory=lambda: ["com", "cn", "ai"])


class DomainCheckItem(BaseModel):
    domain: str
    variant: str
    tld: str
    available: bool | None
    status: str
    provider: str | None = None
    error: str | None = None


class DomainCheckOut(BaseModel):
    base: str
    variants: list[str]
    matrix: list[DomainCheckItem]
