import json
import os
import shutil
import uuid

import aio_pika
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from core.auth import AuthHandler
from core.knowledge_tasks import create_task, get_task, update_task
from core.rag_service import retrieve_user_documents
from schemas.knowledge_schemas import (
    KnowledgeSearchIn,
    KnowledgeSearchOut,
    KnowledgeTaskOut,
    KnowledgeUploadOut,
)

auth_handler = AuthHandler()
router = APIRouter(prefix="/knowledge", tags=["知识库"])

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@127.0.0.1:5672/")
QUEUE_NAME = os.getenv("RAG_QUEUE_NAME", "rag_document_queue")
SUPPORTED_EXTENSIONS = {".txt", ".pdf"}


async def send_to_queue(message_dict: dict):
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        message_body = json.dumps(message_dict).encode("utf-8")
        await channel.default_exchange.publish(
            aio_pika.Message(body=message_body),
            routing_key=queue.name,
        )


@router.post("/upload", response_model=KnowledgeUploadOut)
async def upload_file(
    file: UploadFile = File(...),
    user_id: int = Depends(auth_handler.auth_access_dependency)
):
    current_user_id = int(user_id)
    original_filename = os.path.basename(file.filename or "upload")
    ext = os.path.splitext(original_filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持上传 .txt 或 .pdf 文件")

    task_id = str(uuid.uuid4())
    stored_filename = f"{current_user_id}_{task_id}_{original_filename}"
    file_path = os.path.join(UPLOAD_DIR, stored_filename)
    absolute_path = os.path.abspath(file_path)
    with open(absolute_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    task = create_task(task_id, current_user_id, original_filename, absolute_path)

    task_message = {
        "task_id": task_id,
        "user_id": current_user_id,
        "file_path": absolute_path,
    }
    try:
        await send_to_queue(task_message)
    except Exception as exc:
        update_task(
            task_id,
            status="failed",
            message="知识库任务入队失败",
            error=str(exc),
        )
        raise HTTPException(status_code=503, detail="知识库任务入队失败，请检查 RabbitMQ 服务") from exc

    return {
        "result": "success",
        "task_id": task_id,
        "filename": task["filename"],
        "status": task["status"],
        "message": f"文件 {original_filename} 上传成功！后台正在构建专属知识库",
    }


@router.get("/tasks/{task_id}", response_model=KnowledgeTaskOut)
async def get_knowledge_task(
    task_id: str,
    user_id: int = Depends(auth_handler.auth_access_dependency)
):
    current_user_id = int(user_id)
    task = get_task(task_id)
    if not task or int(task["user_id"]) != current_user_id:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.post("/search", response_model=KnowledgeSearchOut)
async def search_knowledge(
    data: KnowledgeSearchIn,
    user_id: int = Depends(auth_handler.auth_access_dependency)
):
    docs = retrieve_user_documents(int(user_id), data.query, k=data.k)
    return {
        "query": data.query,
        "results": docs,
    }
