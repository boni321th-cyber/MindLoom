# MindLoom Free Tier Policy

## Product promise

MindLoom starts with one genuinely usable **Free** plan priced at $0. All 25
subject engines remain available; the plan limits expensive generation volume,
not access to subjects or learning methods. There is no payment provider,
subscription checkout or paid-only subject gate in this implementation.

## Authenticated Free account allowance

| Resource | Daily allowance | Monthly allowance |
|---|---:|---:|
| AI lesson generation | 5 | 50 |
| AI-generated assessments | 3 | 30 |
| Subject engines | All 25 | All 25 |
| Browser speech synthesis | Included; device/browser capacity applies | Included |
| Browser-native SVG/Canvas visuals | Included; device/browser capacity applies | Included |
| Heavy scientific jobs | Capacity-limited; only when a worker is deployed | Capacity-limited |

Daily and monthly windows use UTC. The backend checks both counters atomically
inside Supabase before invoking a quota-limited AI operation. Concurrent
requests cannot exceed the account counters through a race. The /api/usage
endpoint reads the current allowance without consuming it.

## Guest access

Guest mode remains available without sign-in. To reduce casual abuse, the API
allows two guest lesson requests per hour per observed client identity. This
guard is intentionally best-effort and process-local: serverless instances do
not share memory, and NAT/shared networks can group visitors. It is not a
durable quota, identity system or security boundary. Account-based quotas are
the authoritative Free Tier allowance.

Guest lessons are not saved to a student account. Signing in enables progress
persistence and the higher account allowance.

## Enforcement and migration

- Python policy metadata: src/free_tier.py.
- API enforcement: POST /api/lesson, POST /api/assessment/generate.
- Usage display endpoint: GET /api/usage (authenticated).
- Atomic counter tables and RPC:
  supabase/migrations/20261219090000_mindloom_free_tier_quotas.sql.

**Deployment requirement:** apply the new Supabase migration to the connected
project before deploying the API changes. The migration creates private
usage-counter tables and an authenticated-only SECURITY DEFINER function with
a fixed search path. If the RPC is unavailable, authenticated generation fails
closed with a service-unavailable response; it must not bypass quotas.

The application code and migration have been committed to the GitHub audit
branch, but this does not mean the migration has been applied to Supabase or
the API deployed. Verify the migration, /api/usage, quota boundary behavior,
guest mode, and the deployed commit before enabling this policy in production.

## Cost and reliability rules

1. Free-tier provider quotas are separate from MindLoom's product quotas.
   Provider rate limits, temporary outages and model availability still apply.
2. Keep all subject engines available. Do not make a subject Premium-only.
3. Browser-native speech and visuals should not require a server-side model.
4. Load optional scientific packages only for the capability that needs them.
5. Heavy/native/GPU work must be isolated in a separately budgeted worker;
   unavailable workers should return a clear temporary-unavailable response.
6. Do not promise unlimited compute, permanent free hosting or guaranteed
   uptime from third-party free tiers.
7. If provider costs or abuse rise, adjust quotas transparently rather than
   silently degrading lesson correctness.

## Current limitations

The guest throttle is per-process and best-effort. The current plan does not
yet meter document storage, long-running worker execution, or audio generated
by a remote TTS provider. Browser speech synthesis is local to the user's
browser and subject to browser/device behavior. Heavy-worker quotas should be
introduced only when such workers are actually deployed.
