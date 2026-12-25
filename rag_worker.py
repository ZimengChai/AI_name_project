import asyncio
import json
import os
import sys

import aio_pika

from core.knowledge_tasks import update_task
from core.rag_service import process_and_store_file


RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@127.0.0.1:5672/")
QUEUE_NAME = os.getenv("RAG_QUEUE_NAME", "rag_document_queue")


async def process_message(message: aio_pika.IncomingMessage):
    async with message.process():
        task_data = json.loads(message.body.decode("utf-8"))
        task_id = task_data.get("task_id")
        user_id = task_data.get("user_id")
        file_path = task_data.get("file_path")
        print(f"【worker】开始处理用户 {user_id} 的文件: {file_path}")
        try:
            update_task(task_id, status="processing", message="正在解析文件并写入向量库")
            chunks = process_and_store_file(file_path, user_id)
            update_task(task_id, status="completed", message="知识库构建完成", chunks=chunks)
            print(f"【worker】用户 {user_id} 处理完成")
        except Exception as e:
            update_task(task_id, status="failed", message="知识库构建失败", error=str(e))
            print(f"【worker】处理失败: {e}")


async def main():
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=1)
    queue = await channel.declare_queue(QUEUE_NAME, durable=True)
    print("【*】worker 已启动，等待任务...")
    await queue.consume(process_message)
    await asyncio.Future()

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
