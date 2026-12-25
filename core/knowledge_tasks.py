import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TASK_DB_PATH = Path("uploads") / "rag_tasks.sqlite3"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    TASK_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(TASK_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rag_tasks (
            task_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            status TEXT NOT NULL,
            message TEXT,
            chunks INTEGER,
            error TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def create_task(task_id: str, user_id: int, filename: str, file_path: str) -> dict[str, Any]:
    now = _now_iso()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO rag_tasks (
                task_id, user_id, filename, file_path, status, message, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                user_id,
                filename,
                file_path,
                "queued",
                "文件已上传，等待知识库构建",
                now,
                now,
            ),
        )
        conn.commit()
    task = get_task(task_id)
    if task is None:
        raise RuntimeError("failed to create RAG task")
    return task


def update_task(task_id: str, **fields: Any) -> dict[str, Any] | None:
    allowed = {"status", "message", "chunks", "error"}
    updates = {key: value for key, value in fields.items() if key in allowed}
    updates["updated_at"] = _now_iso()

    assignments = ", ".join(f"{key} = ?" for key in updates)
    values = list(updates.values())
    values.append(task_id)

    with _connect() as conn:
        conn.execute(f"UPDATE rag_tasks SET {assignments} WHERE task_id = ?", values)
        conn.commit()
    return get_task(task_id)


def get_task(task_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM rag_tasks WHERE task_id = ?", (task_id,)).fetchone()
    if row is None:
        return None
    return dict(row)
