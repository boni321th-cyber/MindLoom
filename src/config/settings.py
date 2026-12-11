"""Centralized environment-backed application settings."""

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _int_env(name: str, default: int, minimum: int = 1) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return value if value >= minimum else default


@dataclass(frozen=True)
class Settings:
    app_name: str = "MindLoom"
    environment: str = os.getenv("MINDLOOM_ENV", "development")
    cache_dir: Path = Path(os.getenv("MINDLOOM_CACHE_DIR", "cache"))
    log_level: str = os.getenv("MINDLOOM_LOG_LEVEL", "INFO").upper()
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    ai_daily_budget: int = _int_env("MINDLOOM_AI_DAILY_BUDGET", 300)
    rate_limit_requests: int = _int_env("MINDLOOM_RATE_LIMIT", 15)
    rate_limit_window: int = _int_env("MINDLOOM_RATE_WINDOW", 60)
    upstash_redis_rest_url: str = os.getenv("UPSTASH_REDIS_REST_URL", "").strip()
    upstash_redis_rest_token: str = os.getenv("UPSTASH_REDIS_REST_TOKEN", "").strip()

    @property
    def shared_store_enabled(self) -> bool:
        return bool(self.upstash_redis_rest_url and self.upstash_redis_rest_token)

    @property
    def ai_enabled(self) -> bool:
        return bool(self.groq_api_key)


settings = Settings()
