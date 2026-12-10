"""Centralized settings; secrets are never logged."""

import os
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Settings:
    app_name: str = "MindLoom"
    environment: str = os.getenv("MINDLOOM_ENV", "development")
    cache_dir: Path = Path(os.getenv("MINDLOOM_CACHE_DIR", "cache"))
    log_level: str = os.getenv("MINDLOOM_LOG_LEVEL", "INFO").upper()
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    ai_daily_budget: int = int(os.getenv("MINDLOOM_AI_DAILY_BUDGET", "300"))
    rate_limit_requests: int = int(os.getenv("MINDLOOM_RATE_LIMIT", "15"))
    rate_limit_window: int = int(os.getenv("MINDLOOM_RATE_WINDOW", "60"))

    @property
    def ai_enabled(self) -> bool:
        return bool(self.groq_api_key)

settings = Settings()
