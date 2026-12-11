"""Thread-safe in-process sliding-window request limiter.

For horizontally scaled deployments configure a shared limiter at the edge or
replace this adapter with a shared store. This implementation is per process.
"""
import math
import threading
import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, max_requests=10, time_window=60, max_tracked_users=10000):
        self.max_requests = int(max_requests)
        self.time_window = float(time_window)
        self.max_tracked_users = max(100, int(max_tracked_users))
        if self.max_requests < 1:
            raise ValueError("max_requests must be at least 1")
        if not math.isfinite(self.time_window) or self.time_window <= 0:
            raise ValueError("time_window must be a finite positive number")
        self.user_requests = defaultdict(list)
        self.lock = threading.Lock()

    def _active(self, user_id, now):
        active = [t for t in self.user_requests.get(user_id, ()) if now - t < self.time_window]
        if active:
            self.user_requests[user_id] = active
        else:
            self.user_requests.pop(user_id, None)
        return active

    def _prune(self, now):
        stale = [key for key, values in self.user_requests.items()
                 if not any(now - t < self.time_window for t in values)]
        for key in stale:
            self.user_requests.pop(key, None)
        if len(self.user_requests) > self.max_tracked_users:
            oldest = sorted(self.user_requests, key=lambda key: self.user_requests[key][-1] if self.user_requests[key] else 0)
            for key in oldest[:len(self.user_requests) - self.max_tracked_users]:
                self.user_requests.pop(key, None)

    def can_request(self, user_id="default_user") -> bool:
        now = time.monotonic()
        key = str(user_id)
        with self.lock:
            active = self._active(key, now)
            if len(active) >= self.max_requests:
                return False
            active.append(now)
            self.user_requests[key] = active
            if len(self.user_requests) > self.max_tracked_users:
                self._prune(now)
            return True

    def get_remaining(self, user_id="default_user") -> int:
        now = time.monotonic()
        with self.lock:
            active = self._active(str(user_id), now)
            return max(0, self.max_requests - len(active))
