# Production engine routing and branch parity audit

Audit date: 2026-12-19  
Production branch inspected: `main` at `ae7e574858de61db92c6d32aa2a31455abb678a5`  
Audit branch: `quality/engine-library-integration-audit`

## Findings against the reported production gaps

The reported missing-engine and legacy-routing issues were not reproducible in the inspected `main` commit:

1. `src/engines/global_core.py` exists and declares a mapping for 25 subject engines.
2. All 25 mapped subject module files exist in the `main` tree.
3. `src/engines/cross_discipline_capabilities.py` exists in `main`.
4. `api/index.py` imports `ExecutionOrchestrator` and `get_global_core`. Its lesson path calls `QuestionRouter`, `TaskPlanner` and `ExecutionOrchestrator.execute()`; the orchestrator dispatches subject capabilities through `get_global_core().route(subject, capability, payload)`.
5. No `get_lesson_engine()` call exists in the inspected `api/index.py`.

Relevant inspected main-branch files:
- `api/index.py` blob: `7ead78fee82675d871824d990166d952543bacc3`
- `src/engines/global_core.py` blob: `9acae9763f3ddc1a5a366a7a6a9435efe99984af`
- `src/engines/cross_discipline_capabilities.py` blob: `fc6b1209122a7cb44d2a96d18c00974af6d5314d`

## Guest Authentication and Supabase preservation

The production lesson route explicitly allows requests with no Authorization header as guest requests. If an Authorization header is supplied, it validates the Bearer token with Supabase Auth; invalid supplied credentials do not silently downgrade to guest. Authenticated lesson sessions and activity events are persisted through the existing Supabase REST path.

The audit branch does not replace the API with a copied version. The current batch changes only health reporting. The branch also contains earlier, narrow Supabase compatibility improvements versus the inspected main snapshot: an additional `NEXT_PUBLIC_SUPABASE_ANON_KEY` fallback and distinct HTTP 401 versus 403 error handling. The guest-access policy, Bearer-token validation, Supabase persistence and lesson-route structure remain intact.

## Additional production-readiness guard added in the audit branch

`GlobalCore.health()` now checks that all 25 mapped subject modules and `cross_discipline_capabilities.py` are discoverable in the deployed package tree, without importing optional scientific libraries or eagerly constructing every engine. It reports missing subjects and returns `degraded` if a mapped module or the shared capability module is absent.

`GET /api/health` now propagates this engine readiness state instead of always returning `status: ok`. This catches missing packaged modules at deployment/runtime health-check time. It is a module-presence check, not proof that every capability can execute or that every optional library is installed.

## Deployment caveat

The inspected `main` commit is the GitHub production branch snapshot, not direct evidence of the exact code currently serving on Vercel or Render. Confirm the deployment's resolved commit SHA before claiming the live service is on this snapshot. The audit branch remains a pull request branch and has not been merged by this change.

No authentication implementation was replaced, no Supabase schema or policy was changed, and no tests or dummy engines were added.
