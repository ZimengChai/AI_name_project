from pydantic import BaseModel, Field


class VisualGenerateIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="品牌名或名字")
    style: str = Field("minimal", min_length=1, max_length=40, description="视觉风格")


class VisualGenerateOut(BaseModel):
    name: str
    style: str
    slogan: str
    image_url: str
    prompt: str
    package: list[str]
