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

Provider token usage is now recorded from provider responses for lesson and assessment calls. With Redis, daily and monthly counters are shared; without it, telemetry is process-local and explicitly non-global. Counters include prompt/completion/total tokens, request counts and model-operation counts. Prompts and student identifiers are not stored.\n\nThe request/concurrency gate and token telemetry are not a dollar budget. Accurate cost accounting
requires recording actual provider token usage/model and reconciling it with
provider invoices. Do not infer spend from request count alone. The current
implementation does not yet implement a hard daily/monthly provider spend cap,
automatic provider failover, or per-model token budgeting.

## Durable lesson queue and worker

A Redis-backed RQ queue now provides an optional asynchronous lesson path:

- `POST /api/jobs/lesson` requires a valid authenticated session, consumes the
  normal Free Tier lesson quota, and returns HTTP 202 with a job ID.
- `GET /api/jobs/{job_id}` verifies the job's owner before returning status or
  the finished result. Unknown and other users' jobs both return 404.
- Queue name: `mindloom-lessons`; JSON serialization is used rather than
  RQ's default pickle serializer.
- Job timeout: 150 seconds; successful result retention: 15 minutes; failed
  job retention: 24 hours.
- Worker entrypoint: `python -m src.job_worker`.
- Worker and API must share the same trusted Redis database and
  `MINDLOOM_REDIS_URL`. Run the worker as a separate background service.
- The synchronous `POST /api/lesson` remains supported for existing clients.
- Queue submission fails with HTTP 503 if Redis is not configured/available;
  it never silently falls back to an in-process queue.

This first durable queue handles lesson generation only. It does not yet move
assessment generation, CPU-heavy scientific simulations, or media rendering
into workers. Failed jobs currently consume the quota at enqueue time, and
automatic retry/dead-letter policy is intentionally not enabled until
idempotent provider charging and retry semantics are defined. Configure worker
count and deployment plan only after measuring memory and provider limits.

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
