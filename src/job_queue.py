"""Redis-backed RQ queue for durable asynchronous lesson generation."""
from __future__ import annotations

import os
from typing import Any

from redis import Redis
from rq import Queue
from rq.job import Job
from rq.serializers import JSONSerializer

QUEUE_NAME = "mindloom-lessons"
JOB_TIMEOUT_SECONDS = 150
RESULT_TTL_SECONDS = 900
FAILURE_TTL_SECONDS = 86400


def _connection() -> Redis:
    url = os.getenv("MINDLOOM_REDIS_URL", "").strip()
    if not url:
        raise RuntimeError("Asynchronous lesson jobs require MINDLOOM_REDIS_URL.")
    client = Redis.from_url(
        url, decode_responses=False, socket_connect_timeout=2,
        socket_timeout=2, health_check_interval=30,
    )
    try:
        client.ping()
    except Exception as exc:
        raise RuntimeError("The asynchronous job queue is temporarily unavailable.") from exc
    return client


def _queue() -> Queue:
    return Queue(
        QUEUE_NAME, connection=_connection(), serializer=JSONSerializer,
        default_timeout=JOB_TIMEOUT_SECONDS,
    )


def enqueue_lesson_job(payload: dict[str, Any], owner_id: str) -> Job:
    """Enqueue a JSON-safe lesson request with a server-generated opaque ID."""
    if not isinstance(payload, dict) or not isinstance(owner_id, str) or not owner_id:
        raise RuntimeError("Invalid asynchronous lesson job payload.")
    queue = _queue()
    job = queue.enqueue(
        "src.job_tasks.generate_lesson_job",
        payload,
        owner_id,
        job_timeout=JOB_TIMEOUT_SECONDS,
        result_ttl=RESULT_TTL_SECONDS,
        failure_ttl=FAILURE_TTL_SECONDS,
    )
    job.meta["owner_id"] = owner_id
    job.save_meta()
    return job


def fetch_lesson_job(job_id: str) -> Job | None:
    """Fetch only from the lesson queue's Redis connection."""
    try:
        return Job.fetch(job_id, connection=_connection(), serializer=JSONSerializer)
    except Exception as exc:
        # RQ raises NoSuchJobError for missing jobs; distinguish it from Redis outages.
        from rq.exceptions import NoSuchJobError
        if isinstance(exc, NoSuchJobError):
            return None
        raise RuntimeError("The asynchronous job queue is temporarily unavailable.") from exc
