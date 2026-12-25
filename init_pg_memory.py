import asyncio

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

import settings


async def init_tables():
    print("正在连接 PostgreSQL 并创建 LangGraph 记忆表...")
    async with AsyncPostgresSaver.from_conn_string(settings.LANGGRAPH_DB_URI) as memory:
        await memory.setup()
        print("LangGraph 记忆表创建成功")


if __name__ == "__main__":
    asyncio.run(init_tables())
