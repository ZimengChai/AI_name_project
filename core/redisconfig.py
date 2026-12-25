import os
import redis.asyncio as redis
from typing import AsyncGenerator

# 从环境变量读取 REDIS_HOST，如果没有则默认用本地的 127.0.0.1
redis_host = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_URL = f"redis://{redis_host}:6379/0"

redis_client = redis.from_url(REDIS_URL, encoding="utf-8", decode_responses=True)

async def get_redis_client() -> AsyncGenerator[redis.Redis, None]:
    yield redis_client