"""MindLoom's free-first product limits and best-effort guest protection.

Authenticated quotas are enforced atomically by Supabase RPC. Guest protection is
an in-process abuse guard only; it is deliberately not presented as durable
accounting because serverless instances do not share memory.
"""
from __future__ import annotations

import hashlib
import threading
import time
from collections import OrderedDict, deque

FREE_TIER_POLICY = {
    "id": "free",
    "name": "Free",
    "currency": None,
    "price": 0,
    "lessons": {"daily_limit": 5, "monthly_limit": 50},
    "assessments": {"daily_limit": 3, "monthly_limit": 30},
    "subjects": "all_25",
    "browser_voice": "included",
    "browser_visuals": "included",
    "heavy_jobs": "capacity_limited",
}

_GUEST_LESSONS_PER_HOUR = 2
_GUEST_WINDOW_SECONDS = 60 * 60
_GUEST_MAX_IDENTITIES = 10_000
_guest_events: OrderedDict[str, deque[float]] = OrderedDict()
_guest_lock = threading.Lock()


def consume_guest_lesson(remote_identity: str | None) -> dict:
    """Best-effort per-process guest throttle; stores only a one-way identity hash."""
    identity = (remote_identity or "unknown").strip()[:128] or "unknown"
    key = hashlib.sha256(identity.encode("utf-8", errors="ignore")).hexdigest()
    now = time.monotonic()
    with _guest_lock:
        events = _guest_events.get(key)
        if events is None:
            events = deque()
            _guest_events[key] = events
        else:
            _guest_events.move_to_end(key)
        while events and now - events[0] >= _GUEST_WINDOW_SECONDS:
            events.popleft()
        if len(events) >= _GUEST_LESSONS_PER_HOUR:
            retry_after = max(1, int(_GUEST_WINDOW_SECONDS - (now - events[0])))
            return {
                "allowed": False,
                "used": len(events),
                "limit": _GUEST_LESSONS_PER_HOUR,
                "retry_after": retry_after,
                "scope": "best_effort_instance_window",
            }
        events.append(now)
        while len(_guest_events) > _GUEST_MAX_IDENTITIES:
            _guest_events.popitem(last=False)
        return {
            "allowed": True,
            "used": len(events),
            "limit": _GUEST_LESSONS_PER_HOUR,
            "retry_after": 0,
            "scope": "best_effort_instance_window",
        }
