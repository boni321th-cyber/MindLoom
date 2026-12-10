"""Thread-safe sliding-window request limiter."""

import math
import threading
import time
from collections import defaultdict


class RateLimiter:
    """Protect AI providers and server resources with per-user sliding windows."""

    def __init__(self, max_requests=10, time_window=60):
        self.max_requests = int(max_requests)
        self.time_window = float(time_window)
        if self.max_requests < 1:
            raise ValueError("max_requests must be at least 1")
        if not math.isfinite(self.time_window) or self.time_window <= 0:
            raise ValueError("time_window must be a finite positive number")
        self.user_requests = defaultdict(list)
        self.lock = threading.Lock()

    def can_request(self, user_id="default_user") -> bool:
        """Record and allow a request only when the user is under the limit."""
        current_time = time.time()
        with self.lock:
            active = [
                timestamp
                for timestamp in self.user_requests[user_id]
                if current_time - timestamp < self.time_window
            ]
            if len(active) >= self.max_requests:
                self.user_requests[user_id] = active
                return False
            active.append(current_time)
            self.user_requests[user_id] = active
            return True

    def get_remaining(self, user_id="default_user") -> int:
        """Return the remaining request count in the current sliding window."""
        current_time = time.time()
        with self.lock:
            active = [
                timestamp
                for timestamp in self.user_requests[user_id]
                if current_time - timestamp < self.time_window
            ]
            self.user_requests[user_id] = active
            return max(0, self.max_requests - len(active))
