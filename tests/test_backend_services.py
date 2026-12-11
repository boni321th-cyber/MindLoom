from concurrent.futures import ThreadPoolExecutor
import threading
import time

import pytest

from src.backend.services.cache_service import CacheManager
from src.backend.services.rate_limit_service import RateLimiter
from src.backend.services.task_queue_service import QueueManager


def test_cache_persists_values_between_instances(tmp_path):
    first = CacheManager(disk_cache_dir=tmp_path)
    assert first.set("lesson", {"title": "Demo"}, ttl_seconds=60)
    second = CacheManager(disk_cache_dir=tmp_path)
    assert second.get("lesson") == {"title": "Demo"}


def test_cache_get_or_create_runs_factory_once_for_concurrent_callers(tmp_path):
    cache = CacheManager(disk_cache_dir=tmp_path)
    calls = []
    calls_lock = threading.Lock()

    def factory():
        with calls_lock:
            calls.append(1)
        time.sleep(0.03)
        return {"value": 42}

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: cache.get_or_create("shared", factory), range(6)))

    assert results == [{"value": 42}] * 6
    assert len(calls) == 1


def test_rate_limiter_enforces_sliding_window(monkeypatch):
    clock = {"now": 100.0}
    monkeypatch.setattr("src.backend.services.rate_limit_service.time.monotonic", lambda: clock["now"])
    limiter = RateLimiter(max_requests=2, time_window=60)

    assert limiter.can_request("student-1")
    assert limiter.can_request("student-1")
    assert not limiter.can_request("student-1")
    assert limiter.get_remaining("student-1") == 0

    clock["now"] = 161.0
    assert limiter.can_request("student-1")
    assert limiter.get_remaining("student-1") == 1


def test_task_queue_returns_results_and_exposes_errors():
    queue = QueueManager(max_workers=2)
    try:
        success = queue.submit_task("sum", lambda a, b: a + b, 2, 3)
        assert success.result(timeout=2) == 5
        assert queue.get_task_result("sum") == 5
        assert queue.forget_task("sum")

        def fail():
            raise ValueError("expected test failure")

        failed = queue.submit_task("failure", fail)
        with pytest.raises(ValueError, match="expected test failure"):
            failed.result(timeout=2)
        assert queue.get_task_result("failure") is None
        assert isinstance(queue.get_task_exception("failure"), ValueError)
    finally:
        queue.shutdown(wait=True)


def test_task_queue_rejects_duplicate_active_task_ids():
    queue = QueueManager(max_workers=1)
    release = threading.Event()
    started = threading.Event()

    def blocked():
        started.set()
        release.wait(timeout=3)
        return "done"

    try:
        future = queue.submit_task("same-id", blocked)
        assert started.wait(timeout=2)
        with pytest.raises(ValueError, match="already running"):
            queue.submit_task("same-id", lambda: "wrong")
        release.set()
        assert future.result(timeout=2) == "done"
    finally:
        release.set()
        queue.shutdown(wait=True)


@pytest.mark.parametrize("max_requests,time_window", [(0, 60), (-1, 60), (5, 0), (5, -2)])
def test_rate_limiter_rejects_invalid_configuration(max_requests, time_window):
    with pytest.raises(ValueError):
        RateLimiter(max_requests=max_requests, time_window=time_window)


def test_rate_limiter_keeps_users_isolated(monkeypatch):
    monkeypatch.setattr("src.backend.services.rate_limit_service.time.monotonic", lambda: 10.0)
    limiter = RateLimiter(max_requests=1, time_window=30)
    assert limiter.can_request("student-a")
    assert limiter.can_request("student-b")
    assert not limiter.can_request("student-a")
    assert limiter.get_remaining("student-b") == 0
