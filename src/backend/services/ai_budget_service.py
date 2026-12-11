"""Daily AI request budget with optional atomic shared Redis storage."""
import threading
from datetime import date


_SHARED_BUDGET_SCRIPT = """
local used = redis.call('INCR', KEYS[1])
if used == 1 then redis.call('EXPIRE', KEYS[1], 172800) end
if used > tonumber(ARGV[1]) then
  redis.call('DECR', KEYS[1])
  return 0
end
return 1
"""


class DailyAIBudget:
    def __init__(self, daily_limit=300, shared_store=None):
        self.daily_limit = int(daily_limit)
        if self.daily_limit < 1:
            raise ValueError("daily_limit must be at least 1")
        self.shared_store = shared_store
        self._day = date.today()
        self._used = 0
        self._lock = threading.Lock()

    def consume(self, amount=1):
        amount = int(amount)
        if amount < 1:
            raise ValueError("amount must be at least 1")
        if self.shared_store is not None:
            day_key = date.today().strftime("%Y%m%d")
            return bool(self.shared_store.eval(
                _SHARED_BUDGET_SCRIPT,
                keys=[f"mindloom:ai-budget:{day_key}"],
                args=[self.daily_limit, amount],
            )) if amount == 1 else self._consume_shared_amount(amount, day_key)
        with self._lock:
            today = date.today()
            if today != self._day:
                self._day, self._used = today, 0
            if self._used + amount > self.daily_limit:
                return False
            self._used += amount
            return True

    def _consume_shared_amount(self, amount, day_key):
        script = """
local used = redis.call('INCRBY', KEYS[1], ARGV[1])
if used == tonumber(ARGV[1]) then redis.call('EXPIRE', KEYS[1], 172800) end
if used > tonumber(ARGV[2]) then
  redis.call('DECRBY', KEYS[1], ARGV[1])
  return 0
end
return 1
"""
        return bool(self.shared_store.eval(
            script, keys=[f"mindloom:ai-budget:{day_key}"],
            args=[amount, self.daily_limit],
        ))

    def snapshot(self):
        with self._lock:
            today = date.today()
            if today != self._day:
                self._day, self._used = today, 0
            return {"limit": self.daily_limit, "used": self._used,
                    "remaining": max(0, self.daily_limit - self._used),
                    "scope": "shared" if self.shared_store is not None else "process"}
