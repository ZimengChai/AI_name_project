import os
from datetime import timedelta
from pathlib import Path


def _load_dotenv() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    return int(value)


DB_URI = os.getenv(
    "DB_URI",
    "postgresql+asyncpg://postgres:your_password@127.0.0.1:5432/ainame",
)
LANGGRAPH_DB_URI = os.getenv(
    "LANGGRAPH_DB_URI",
    "postgresql://postgres:your_password@127.0.0.1:5432/ainame",
)

test_mode = _bool_env("TEST_MODE", True)

MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
MAIL_FROM = os.getenv("MAIL_FROM", MAIL_USERNAME)
MAIL_PORT = _int_env("MAIL_PORT", 587)
MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.qq.com")
MAIL_FROM_NAME = os.getenv("MAIL_FROM_NAME", "ainameapp")
MAIL_STARTTLS = _bool_env("MAIL_STARTTLS", True)
MAIL_SSL_TLS = _bool_env("MAIL_SSL_TLS", False)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-before-deploy")
JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=_int_env("JWT_ACCESS_TOKEN_EXPIRES_DAYS", 1))
JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=_int_env("JWT_REFRESH_TOKEN_EXPIRES_DAYS", 30))

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "replace-with-your-deepseek-api-key")
