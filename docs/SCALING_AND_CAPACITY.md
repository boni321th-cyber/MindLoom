# MindLoom Scaling and Capacity Controls

## Current verified boundary

The API's original rate limiter and queue manager are process-local. A process-local
lock protects threads in one Python process only; it does not coordinate separate
Render instances or Vercel serverless invocations. A thread pool is not a durable
distributed job queue. No concurrent-user capacity number is currently certified.

## Shared provider admission control

`src/distributed_limits.py` adds an optional Redis-backed provider admission gate:

- Atomic sliding-window request limit across instances (default 60 requests/minute).
- Atomic provider concurrency semaphore across instances (default 12 active calls).
- Lease release in a `finally` path; Redis lease TTL is a crash-recovery backstop.
- Redis is configured with `MINDLOOM_REDIS_URL`.
- `GET /api/health` reports `provider_capacity.mode` without exposing credentials.
- Without Redis, the API explicitly reports `process_local_fallback`; this is not
  distributed protection.
- Set `MINDLOOM_REQUIRE_DISTRIBUTED_LIMITS=true` to fail closed if Redis is absent
  or unavailable. Do this only after provisioning Redis and validating connectivity.

Both lesson generation and assessment model calls use this gate before each provider operation. Requests
rejected by the provider RPM/concurrency gate receive HTTP 429. If required shared
capacity control is unavailable, generation fails closed with HTTP 503.

## Cost controls still required

The request/concurrency gate is not a dollar budget. Accurate cost accounting
requires recording actual provider token usage/model and reconciling it with
provider invoices. Do not infer spend from request count alone. The current
implementation does not yet implement a hard daily/monthly provider spend cap,
automatic provider failover, or per-model token budgeting.

## Queue and worker scaling

The existing `src/queue_manager.py` is an in-process `ThreadPoolExecutor`.
It remains suitable only for short best-effort background work inside one
process. It is not a persistent queue and must not be used as the durability
boundary for long-running lessons, assessments, scientific simulations, or
media jobs. A future worker rollout should use a durable Redis-backed queue
(e.g. RQ/Celery or a Redis Streams consumer group), idempotent job IDs,
bounded retries/dead-letter handling, per-job timeouts, and separate worker
profiles for CPU/native/GPU workloads. Do not enqueue a job until the API and
frontend expose an authenticated job-status/result contract.

## Database and load testing

Database connection pooling and query optimization require inspection of the
actual Supabase project limits, PostgREST query plans, connection usage and
traffic patterns. The API currently uses HTTP/PostgREST rather than a direct
PostgreSQL connection pool; do not add PgBouncer settings blindly.

A load test is valid only when run against a controlled staging deployment with
provider spend caps and synthetic accounts. Increase concurrency in stages:
100, 500, 1,000, 5,000 and 10,000. Record p50/p95/p99 latency, throughput,
HTTP 429/5xx rates, provider latency/errors/tokens, CPU, memory, database
latency/connections and cost per successful lesson. Stop automatically when
error rate, latency, resource saturation or spend crosses a predefined guardrail.

## Deployment notes

Install Redis (the Python client is in the base requirements) and set the
Redis URL in the deployment secret store. Start with the non-fail-closed mode,
verify `/api/health` reports `redis_shared`, then enable
`MINDLOOM_REQUIRE_DISTRIBUTED_LIMITS=true`. The repository's Render blueprint
adds the environment variable placeholders but does not provision a paid Redis
service or change the Render plan. Never commit Redis credentials.
