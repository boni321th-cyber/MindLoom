"""Thread-safe background task queue with observable failures and cancellation."""

import concurrent.futures
import threading
from typing import Callable


class QueueManager:
    """Manage background jobs without hiding task exceptions."""

    def __init__(self, max_workers=6):
        if int(max_workers) < 1:
            raise ValueError("max_workers must be at least 1")
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=int(max_workers))
        self.futures = {}
        self.lock = threading.Lock()
        self._shutdown = False

    def submit_task(self, task_id, fn: Callable, *args, **kwargs):
        """Submit a named job; active task IDs cannot be silently overwritten."""
        task_id = str(task_id or "").strip()
        if not task_id:
            raise ValueError("task_id is required")
        if not callable(fn):
            raise TypeError("fn must be callable")
        with self.lock:
            if self._shutdown:
                raise RuntimeError("QueueManager is shut down")
            current = self.futures.get(task_id)
            if current is not None and not current.done():
                raise ValueError(f"Task is already running: {task_id}")
            future = self.executor.submit(fn, *args, **kwargs)
            self.futures[task_id] = future
            return future

    def is_task_done(self, task_id):
        with self.lock:
            future = self.futures.get(task_id)
            return future.done() if future else True

    def get_task_result(self, task_id):
        """Return completed result; return None while pending or after failure."""
        with self.lock:
            future = self.futures.get(task_id)
        if future is None or not future.done() or future.cancelled():
            return None
        try:
            return future.result()
        except Exception:
            return None

    def get_task_exception(self, task_id):
        """Return the original exception for a failed completed task."""
        with self.lock:
            future = self.futures.get(task_id)
        if future is None or not future.done() or future.cancelled():
            return None
        try:
            future.result()
        except Exception as exc:
            return exc
        return None

    def cancel_task(self, task_id):
        with self.lock:
            future = self.futures.get(task_id)
        return future.cancel() if future else False

    def forget_task(self, task_id):
        with self.lock:
            future = self.futures.get(task_id)
            if future is None or not future.done():
                return False
            del self.futures[task_id]
            return True

    def shutdown(self, wait=False):
        with self.lock:
            if self._shutdown:
                return
            self._shutdown = True
        self.executor.shutdown(wait=wait, cancel_futures=not wait)
