from pydantic import BaseModel, Field, model_validator
from typing import Annotated, List, Literal


#名字类
class NameSchema(BaseModel):
    name: Annotated[str, Field(..., description="The name of the person")]
    reference: Annotated[str, Field(..., description="The name of the person from where")]
    moral: Annotated[str, Field(..., description="寓意")]
    domain: str = Field(..., description="为该品牌设计的纯小写.com域名，例如：astar.com")
    domain_status: str = Field(default="正在查询...", description="域名的注册状态")
    five_elements: str = Field(default="", description="五行分析")
    feng_shui: str = Field(default="", description="风水分析")
    deep_analysis: str = Field(default="", description="寓意深度解析")

#  我们给大模型一个要求，让他起名字，一次性起多个名字。所以结构如下
class NameResultSchema(BaseModel):
    names:List[NameSchema]

CategoryLiteral= Literal["人名","企业名","宠物名"]
class NameIn(BaseModel):
    category: Annotated[CategoryLiteral, Field(..., description="命名的分类")]
    surname:Annotated[str,Field("",description="The surname of the name")]
    gender:Annotated[Literal["不限","男","女"],Field("",description="The gender of the name")]
    length:Annotated[str,Field("",description="The length of the name")]
    other:Annotated[str|None,Field("",description="The other person")]
    exclude:Annotated[list[str],Field([],description="The exclude person")]
    result_count: int = Field(5, ge=1, le=10, description="生成候选名字数量")
    analysis_level: Literal["basic", "detailed"] = Field("basic", description="解析深度")

    @model_validator(mode="after")#接收所有参数后
    def validate(self):
        if self.category == "人名" and not self.surname:
            raise ValueError("给人起名字时必须指定姓氏")
        #因为用户调用NameIn必定期望返回的是对象
        return self


class NameOut(BaseModel):
    names:List[NameSchema]


class NameOutSchemaWithThreadOut(BaseModel):
    thread_id: str
    names:List[NameSchema]

# 为了调整需求，开发一个接收参数的类
class FeedbackSchema(BaseModel):
    thread_id: str = Field(..., description="会话ID")
    category: CategoryLiteral = Field(..., description="分类")
    feedback: str = Field(..., description="用户的修改意见")
