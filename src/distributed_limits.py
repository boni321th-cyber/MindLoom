"""Shared provider admission control for multi-instance MindLoom deployments.

When MINDLOOM_REDIS_URL is configured, rate and concurrency admission is atomic
across API instances. Without Redis this module deliberately reports and uses a
process-local fallback; set MINDLOOM_REQUIRE_DISTRIBUTED_LIMITS=true to fail
closed instead. It does not estimate or claim provider spend.
"""
from __future__ import annotations

import os
import threading
import time
import uuid
from collections import deque
from contextlib import contextmanager
from typing import Iterator

try:
    from redis import Redis
    from redis.exceptions import RedisError
except ImportError:  # Redis is a deployment dependency, not required for local use.
    Redis = None  # type: ignore[assignment,misc]
    RedisError = Exception  # type: ignore[assignment,misc]

_PROVIDER_RPM = max(1, int(os.getenv("MINDLOOM_PROVIDER_RPM", "60")))
_PROVIDER_CONCURRENCY = max(1, int(os.getenv("MINDLOOM_PROVIDER_CONCURRENCY", "12")))
_WINDOW_MS = 60_000
_REDIS_PREFIX = os.getenv("MINDLOOM_REDIS_PREFIX", "mindloom:prod")
_client = None
_client_lock = threading.Lock()
_local_lock = threading.Lock()
_local_requests: deque[float] = deque()
_local_active = 0

_ADMIT_SCRIPT = """
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local concurrency_limit = tonumber(ARGV[4])
local token = ARGV[5]
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
local used = redis.call('ZCARD', KEYS[1])
redis.call('ZREMRANGEBYSCORE', KEYS[2], '-inf', now)
local active = redis.call('ZCARD', KEYS[2])
if used >= limit then return {0, 'provider_rate_limited', used, active} end
if active >= concurrency_limit then return {0, 'provider_busy', used, active} end
redis.call('ZADD', KEYS[1], now, token)
redis.call('PEXPIRE', KEYS[1], window * 2)
redis.call('ZADD', KEYS[2], now + 300000, token)
redis.call('PEXPIRE', KEYS[2], 600000)
return {1, 'ok', used + 1, active + 1}
"""
_RELEASE_SCRIPT = """
redis.call('ZREM', KEYS[1], ARGV[1])
return 1
"""


def _required() -> bool:
    return os.getenv("MINDLOOM_REQUIRE_DISTRIBUTED_LIMITS", "false").strip().lower() in {"1", "true", "yes", "on"}


def _redis_client():
    global _client
    url = os.getenv("MINDLOOM_REDIS_URL", "").strip()
    if not url:
        return None
    if Redis is None:
        raise RuntimeError("redis_package_missing")
    with _client_lock:
        if _client is None:
            _client = Redis.from_url(
                url, decode_responses=True, socket_connect_timeout=1,
                socket_timeout=1, health_check_interval=30,
            )
        return _client


class ProviderLease:
    def __init__(self, redis_client=None, token: str | None = None):
        self._redis = redis_client
        self._token = token
        self._released = False

    def release(self) -> None:
        global _local_active
        if self._released:
            return
        self._released = True
        if self._redis is not None:
            try:
                self._redis.eval(_RELEASE_SCRIPT, 1, f"{_REDIS_PREFIX}:provider:active", self._token or "")
            except (RedisError, OSError, TimeoutError):
                # The bounded lease expires automatically if Redis disappears.
                pass
        else:
            with _local_lock:
                _local_active = max(0, _local_active - 1)


def acquire_provider_lease() -> tuple[ProviderLease, dict]:
    """Admit one provider call or raise RuntimeError with a stable reason."""
    global _local_active
    token = uuid.uuid4().hex
    try:
        client = _redis_client()
        if client is not None:
            now_ms = int(time.time() * 1000)
            result = client.eval(
                _ADMIT_SCRIPT, 2,
                f"{_REDIS_PREFIX}:provider:requests",
                f"{_REDIS_PREFIX}:provider:active",
                now_ms, _WINDOW_MS, _PROVIDER_RPM, _PROVIDER_CONCURRENCY, token,
            )
            if int(result[0]) != 1:
                raise RuntimeError(str(result[1]))
            return ProviderLease(client, token), {
                "mode": "redis_shared", "rpm_limit": _PROVIDER_RPM,
                "concurrency_limit": _PROVIDER_CONCURRENCY,
                "requests_in_window": int(result[2]), "active": int(result[3]),
            }
        if _required():
            raise RuntimeError("distributed_limits_required_but_redis_not_configured")
    except (RedisError, OSError, TimeoutError) as exc:
        if _required():
            raise RuntimeError("distributed_limits_unavailable") from exc
        client = None
    now = time.monotonic()
    with _local_lock:
        while _local_requests and now - _local_requests[0] >= 60:
            _local_requests.popleft()
        if len(_local_requests) >= _PROVIDER_RPM:
            raise RuntimeError("provider_rate_limited")
        if _local_active >= _PROVIDER_CONCURRENCY:
            raise RuntimeError("provider_busy")
        _local_requests.append(now)
        _local_active += 1
        return ProviderLease(), {
            "mode": "process_local_fallback", "rpm_limit": _PROVIDER_RPM,
            "concurrency_limit": _PROVIDER_CONCURRENCY,
            "requests_in_window": len(_local_requests), "active": _local_active,
        }


@contextmanager
def provider_request() -> Iterator[dict]:
    """Context manager that always releases the concurrency lease."""
    lease, metadata = acquire_provider_lease()
    try:
        yield metadata
    finally:
        lease.release()


def provider_limit_health() -> dict:
    """Non-secret operational status; does not expose Redis connection details."""
    configured = bool(os.getenv("MINDLOOM_REDIS_URL", "").strip())
    required = _required()
    if not configured:
        return {"mode": "process_local_fallback", "distributed_required": required,
                "ready": not required, "rpm_limit": _PROVIDER_RPM,
                "concurrency_limit": _PROVIDER_CONCURRENCY}
    try:
        client = _redis_client()
        client.ping()
        return {"mode": "redis_shared", "distributed_required": required,
                "ready": True, "rpm_limit": _PROVIDER_RPM,
                "concurrency_limit": _PROVIDER_CONCURRENCY}
    except Exception:
        return {"mode": "redis_unavailable", "distributed_required": required,
                "ready": not required, "rpm_limit": _PROVIDER_RPM,
                "concurrency_limit": _PROVIDER_CONCURRENCY}

_USAGE_SCRIPT = """
redis.call('HINCRBY', KEYS[1], 'requests', 1)
redis.call('HINCRBY', KEYS[1], 'prompt_tokens', tonumber(ARGV[1]))
redis.call('HINCRBY', KEYS[1], 'completion_tokens', tonumber(ARGV[2]))
redis.call('HINCRBY', KEYS[1], 'total_tokens', tonumber(ARGV[1]) + tonumber(ARGV[2]))
redis.call('HINCRBY', KEYS[1], 'model:' .. ARGV[3], 1)
redis.call('EXPIRE', KEYS[1], tonumber(ARGV[4]))
return redis.call('HGETALL', KEYS[1])
"""


def record_provider_usage(response, model: str, operation: str) -> dict:
    """Record provider-reported token usage; never estimate money from request count."""
    usage = getattr(response, "usage", None)
    prompt = int(getattr(usage, "prompt_tokens", 0) or 0)
    completion = int(getattr(usage, "completion_tokens", 0) or 0)
    if prompt < 0 or completion < 0:
        return {"recorded": False, "reason": "invalid_usage"}
    safe_model = str(model or "unknown")[:100].replace(" ", "_")
    safe_operation = str(operation or "unknown")[:32].replace(" ", "_")
    day = time.strftime("%Y%m%d", time.gmtime())
    month = time.strftime("%Y%m", time.gmtime())
    keys = [f"{_REDIS_PREFIX}:usage:{day}", f"{_REDIS_PREFIX}:usage:{month}"]
    try:
        client = _redis_client()
        if client is not None:
            for key, ttl in zip(keys, (172800, 5356800)):
                client.eval(_USAGE_SCRIPT, 1, key, prompt, completion,
                            f"{safe_operation}:{safe_model}", ttl)
            daily = client.hgetall(keys[0])
            return {"recorded": True, "mode": "redis_shared",
                    "prompt_tokens_today": int(daily.get("prompt_tokens", 0)),
                    "completion_tokens_today": int(daily.get("completion_tokens", 0)),
                    "total_tokens_today": int(daily.get("total_tokens", 0)),
                    "requests_today": int(daily.get("requests", 0))}
    except Exception:
        pass
    with _local_lock:
        _local_usage["requests"] += 1
        _local_usage["prompt_tokens"] += prompt
        _local_usage["completion_tokens"] += completion
        _local_usage["total_tokens"] += prompt + completion
    return {"recorded": True, "mode": "process_local_fallback",
            "prompt_tokens_today": _local_usage["prompt_tokens"],
            "completion_tokens_today": _local_usage["completion_tokens"],
            "total_tokens_today": _local_usage["total_tokens"],
            "requests_today": _local_usage["requests"]}


_local_usage = {"requests": 0, "prompt_tokens": 0,
                "completion_tokens": 0, "total_tokens": 0}
