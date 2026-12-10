import time
from collections import defaultdict
import threading

class RateLimiter:
    """
    Thread-safe sliding-window rate limiter to protect Groq API and server resources.
    Designed for scaling up to 10,000+ concurrent users.
    """
    def __init__(self, max_requests=10, time_window=60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.user_requests = defaultdict(list)
        self.lock = threading.Lock()
    
    def can_request(self, user_id="default_user") -> bool:
        """
        Check if user is within rate limit and record timestamp if allowed.
        """
        current_time = time.time()
        with self.lock:
            # Filter timestamps within sliding window
            self.user_requests[user_id] = [
                t for t in self.user_requests[user_id]
                if current_time - t < self.time_window
            ]
            
            if len(self.user_requests[user_id]) >= self.max_requests:
                return False
            
            self.user_requests[user_id].append(current_time)
            return True

    def get_remaining(self, user_id="default_user") -> int:
        """Returns remaining allowed requests in current window."""
        current_time = time.time()
        with self.lock:
            active = [t for t in self.user_requests[user_id] if current_time - t < self.time_window]
            return max(0, self.max_requests - len(active))

