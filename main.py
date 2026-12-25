from fastapi import Depends,FastAPI
from fastapi_mail import FastMail,MessageSchema, MessageType

from dependencies import get_mail

from core.admin_seed import ensure_default_admin
from routers.admin_router import router as admin_router
from routers.auth_router import router as auth_router
from routers.domain_router import router as domain_router
from routers.feedback_router import router as feedback_router
from routers.inspiration_router import router as inspiration_router
from routers.invite_router import distributor_router, invite_router
from routers.name_router import router as name_router
from routers.platform_router import router as platform_router
from routers.rag_router import router as rag_router
from routers.user_router import router as user_router
from routers.visual_router import router as visual_router
app = FastAPI()

app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(domain_router)
app.include_router(feedback_router)
app.include_router(inspiration_router)
app.include_router(invite_router)
app.include_router(distributor_router)
app.include_router(name_router)
app.include_router(platform_router)
app.include_router(rag_router)
app.include_router(user_router)
app.include_router(visual_router)


@app.on_event("startup")
async def startup_seed_default_admin():
    await ensure_default_admin()


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}

@app.get("/mail/test")
async def mail_test(email: str,mail:FastMail=Depends(get_mail)):
    message=MessageSchema(
        subject="ainame验证码",#主题
        recipients=[email],#接收者
        body=f"Hello {email}",
        subtype=MessageType.plain
    )
    await mail.send_message(message)#这里先暂停，把执行权交给其他协程，等结果回来再继续。
    return {"message": "邮件发送成功"}


from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
