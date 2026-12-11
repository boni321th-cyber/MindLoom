from src.rate_limiter import RateLimiter
from src.queue_manager import QueueManager


def test_rate_limiter_allows_then_blocks_within_window(monkeypatch):
    import src.backend.services.rate_limit_service as module
    clock = {"now": 100.0}
    monkeypatch.setattr(module.time, "monotonic", lambda: clock["now"])
    limiter = RateLimiter(max_requests=2, time_window=30)
    assert limiter.can_request("student-1") is True
    assert limiter.can_request("student-1") is True
    assert limiter.can_request("student-1") is False
    clock["now"] = 131.0
    assert limiter.can_request("student-1") is True


def test_rate_limiter_isolates_sessions():
    limiter = RateLimiter(max_requests=1, time_window=60)
    assert limiter.can_request("session-a") is True
    assert limiter.can_request("session-a") is False
    assert limiter.can_request("session-b") is True


def test_queue_manager_returns_task_result():
    queue = QueueManager(max_workers=1)
    try:
        future = queue.submit_task("sum", lambda a, b: a + b, 4, 5)
        assert future.result(timeout=5) == 9
        assert queue.is_task_done("sum") is True
        assert queue.get_task_result("sum") == 9
    finally:
        queue.shutdown(wait=True)


def test_queue_manager_handles_failed_task():
    queue = QueueManager(max_workers=1)
    try:
        def fail():
            raise RuntimeError("expected")
        future = queue.submit_task("failure", fail)
        try:
            future.result(timeout=5)
        except RuntimeError:
            pass
        assert queue.is_task_done("failure") is True
        assert queue.get_task_result("failure") is None
        assert isinstance(queue.get_task_exception("failure"), RuntimeError)
        assert queue.forget_task("failure") is True
    finally:
        queue.shutdown(wait=True)

def test_queue_rejects_duplicate_active_task_id():
    import threading
    import pytest

    queue = QueueManager(max_workers=1)
    started = threading.Event()
    release = threading.Event()
    def blocked():
        started.set()
        release.wait(timeout=5)
        return "done"
    try:
        future = queue.submit_task("same-id", blocked)
        assert started.wait(timeout=5)
        with pytest.raises(ValueError, match="already running"):
            queue.submit_task("same-id", lambda: "other")
        release.set()
        assert future.result(timeout=5) == "done"
    finally:
        release.set()
        queue.shutdown(wait=True)
