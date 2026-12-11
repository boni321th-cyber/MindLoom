"""Daily AI request budget.

This lightweight adapter is process-local. A shared Redis/database adapter is
required for a strict account-wide budget across multiple serverless instances.
"""
import threading
from datetime import date


class DailyAIBudget:
    def __init__(self, daily_limit=300):
        self.daily_limit = int(daily_limit)
        if self.daily_limit < 1:
            raise ValueError("daily_limit must be at least 1")
        self._day = date.today()
        self._used = 0
        self._lock = threading.Lock()

    def consume(self, amount=1):
        amount = int(amount)
        if amount < 1:
            raise ValueError("amount must be at least 1")
        with self._lock:
            today = date.today()
            if today != self._day:
                self._day, self._used = today, 0
            if self._used + amount > self.daily_limit:
                return False
            self._used += amount
            return True

    def snapshot(self):
        with self._lock:
            today = date.today()
            if today != self._day:
                self._day, self._used = today, 0
            return {"limit": self.daily_limit, "used": self._used,
                    "remaining": max(0, self.daily_limit - self._used),
                    "scope": "process"}
