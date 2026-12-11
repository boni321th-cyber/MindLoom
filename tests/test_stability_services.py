import json
from datetime import datetime, timedelta

from src.backend.services.ai_budget_service import DailyAIBudget
from src.backend.services.cache_service import CacheManager
from src.backend.services.rate_limit_service import RateLimiter


def test_rate_limiter_rejects_over_limit_and_expires_entries(monkeypatch):
    import src.backend.services.rate_limit_service as module

    now = [100.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: now[0])
    limiter = RateLimiter(max_requests=2, time_window=10)
    assert limiter.can_request("student")
    assert limiter.can_request("student")
    assert not limiter.can_request("student")
    assert limiter.get_remaining("student") == 0
    now[0] = 111.0
    assert limiter.can_request("student")
    assert limiter.get_remaining("student") == 1


def test_rate_limiter_bounds_tracked_users():
    limiter = RateLimiter(max_requests=2, time_window=60, max_tracked_users=100)
    for index in range(150):
        limiter.can_request(f"user-{index}")
    assert len(limiter.user_requests) <= 100


def test_daily_ai_budget_enforces_limit_and_reports_usage():
    budget = DailyAIBudget(daily_limit=2)
    assert budget.consume()
    assert budget.consume()
    assert not budget.consume()
    assert budget.snapshot()["used"] == 2
    assert budget.snapshot()["remaining"] == 0


def test_cache_cleanup_removes_expired_files_and_enforces_disk_caps(tmp_path):
    cache = CacheManager(
        disk_cache_dir=str(tmp_path),
        max_disk_size_mb=1,
        max_disk_files=2,
        cleanup_interval=100,
    )
    cache.set("expired", {"v": 1}, ttl_seconds=1)
    expired_path = next(cache.lessons_dir.glob("*.json"))
    payload = json.loads(expired_path.read_text(encoding="utf-8"))
    payload["expires_at"] = (datetime.now() - timedelta(days=1)).isoformat()
    expired_path.write_text(json.dumps(payload), encoding="utf-8")
    cache.set("one", {"v": "1"})
    cache.set("two", {"v": "2"})
    cache.set("three", {"v": "3"})
    cache.cleanup_disk()
    files = list(cache.lessons_dir.glob("*.json"))
    assert len(files) <= 2
    assert all("expired" not in path.name for path in files)
