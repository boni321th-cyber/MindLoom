from src.config.settings import _int_env
from src.backend.services.ai_service import AIEngine as ServiceAI
from src.ai_engine import AIEngine as LegacyAI
from src.backend.services.cache_service import CacheManager as ServiceCache
from src.cache_manager import CacheManager as LegacyCache
from src.backend.services.rate_limit_service import RateLimiter as ServiceLimiter
from src.rate_limiter import RateLimiter as LegacyLimiter
from src.backend.services.task_queue_service import QueueManager as ServiceQueue
from src.queue_manager import QueueManager as LegacyQueue


def test_invalid_integer_settings_fall_back(monkeypatch):
    monkeypatch.setenv("MINDLOOM_TEST_VALUE", "not-a-number")
    assert _int_env("MINDLOOM_TEST_VALUE", 12) == 12
    monkeypatch.setenv("MINDLOOM_TEST_VALUE", "0")
    assert _int_env("MINDLOOM_TEST_VALUE", 12) == 12
    monkeypatch.setenv("MINDLOOM_TEST_VALUE", "7")
    assert _int_env("MINDLOOM_TEST_VALUE", 12) == 7


def test_legacy_service_imports_remain_compatible():
    assert ServiceAI is LegacyAI
    assert ServiceCache is LegacyCache
    assert ServiceLimiter is LegacyLimiter
    assert ServiceQueue is LegacyQueue

def test_frontend_legacy_imports_remain_compatible():
    from src.frontend.builder_panel import render_builder_panel as current_builder
    from src.ui.builder_panel import render_builder_panel as legacy_builder
    from src.frontend.theme import apply_theme as current_theme
    from src.ui.theme import apply_theme as legacy_theme

    assert current_builder is legacy_builder
    assert current_theme is legacy_theme
