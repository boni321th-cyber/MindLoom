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

## Explicit subject selection must preserve the selected capability

A follow-up review found that the API's explicit subject-selection block always
replaced the router's validated capability with `domain_query`. That kept
subject-engine invocation possible but silently disabled structured operations
such as Mathematics calculus/linear algebra and Physics calculations, even
when QuestionRouter had correctly selected a matching capability.

The API now preserves the router's capability and payload when the detected
subject matches the student's explicit subject selection. It falls back to the
bounded text-only `domain_query` only when the detected subject differs or the
capability/payload is unusable. This keeps the UI's subject choice authoritative
without discarding a valid operation. General mode continues to use automatic
subject detection. Guest authentication, Bearer-token validation and Supabase
persistence are unchanged.

This is a source-level correction on the audit branch. Verify it against the
deployed commit with both a conceptual question and a structured calculation;
a generated lesson by itself is not proof that the selected capability ran.


## Deployment caveat

The inspected `main` commit is the GitHub production branch snapshot, not direct evidence of the exact code currently serving on Vercel or Render. Confirm the deployment's resolved commit SHA before claiming the live service is on this snapshot. The audit branch remains a pull request branch and has not been merged by this change.

No authentication implementation was replaced, no Supabase schema or policy was changed, and no tests or dummy engines were added.


## Follow-up routing defect and correction (2026-12-19)

A source-path review found a real fallback gap: `QuestionRouter` could return an
empty capability for a dedicated subject when the model omitted or supplied an
invalid capability. `ExecutionOrchestrator` correctly dispatches only a
non-empty capability, so those conceptual questions could fall through to the
shared Global AI lesson generator without invoking the matching subject engine.

The router now applies a deterministic fallback after capability-contract
validation: for any of the 25 subjects registered in `_ENGINE_CONTRACTS`, an
empty capability is replaced with `domain_query` and the full original question.
This is a text-only, bounded contract; calculation capabilities still require
their required values to be explicitly grounded in the student's question.
`general` and `science` are intentionally excluded because they use the shared
Global AI path.

This change is on the audit PR branch. It is not live until the branch is
reviewed/merged and Render deploys the corresponding commit. Live OpenAPI and
lesson POST checks must be repeated against the exact Render deployment SHA.


## Live verification procedure (PowerShell)

Do not use `/api/health = ok` as proof that lesson generation works. Run the
checks below against the exact Render service URL after its deployment SHA is
confirmed. These commands do not send an Authorization header, so the POST is a
Guest Mode integration check.

```powershell
$base = "https://YOUR-RENDER-SERVICE.onrender.com"

# 1. Confirm the live OpenAPI subject contract.
$openapi = Invoke-RestMethod "$base/openapi.json"
$pattern = $openapi.components.schemas.LessonRequest.properties.subject.pattern
$subjects = ($pattern -replace '^\^\(', '' -replace '\)\$$', '') -split '\|'
"OpenAPI accepted values: $($subjects.Count)"
$subjects
if ($subjects.Count -ne 27) { throw "Expected 25 dedicated subjects plus general and science." }

# 2. Confirm architecture health reports all 25 subject modules.
$health = Invoke-RestMethod "$base/api/health"
$health.status
$health.engine_architecture.architecture
"Registered dedicated engines: $($health.engine_architecture.registered_subject_engines.Count)"
"Missing engines: $($health.engine_architecture.missing_subject_engines -join ', ')"
if ($health.engine_architecture.status -ne "ready") { throw "Engine architecture is not ready." }
if ($health.engine_architecture.registered_subject_engines.Count -ne 25) { throw "Expected 25 registered engines." }
if ($health.engine_architecture.missing_subject_engines.Count -ne 0) { throw "One or more engine modules are missing." }

# 3. Guest Mode live lesson POST. No Authorization header is sent.
$body = @{
    question = "Explain what a derivative means in calculus, step by step, with an intuitive example."
    subject  = "mathematics"
    level    = "beginner"
} | ConvertTo-Json
$lesson = Invoke-RestMethod -Method Post -Uri "$base/api/lesson" -ContentType "application/json" -Body $body -TimeoutSec 180
if (-not $lesson.ok) { throw "Guest lesson generation failed: $($lesson | ConvertTo-Json -Depth 12)" }
if ($lesson.lesson.steps.Count -lt 3) { throw "Lesson response has fewer than three steps." }
$lesson.route.subject
$lesson.engine_architecture
$lesson.engine_execution.status
$lesson.engine_execution.executions | ConvertTo-Json -Depth 12
$subjectExecution = @($lesson.engine_execution.executions | Where-Object { $_.subject -eq "mathematics" })
if ($subjectExecution.Count -lt 1) { throw "Lesson succeeded but the Mathematics subject engine was not invoked." }
if (-not ($subjectExecution | Where-Object { $_.ok -eq $true })) { throw "Mathematics engine execution did not succeed." }
"PASS: guest lesson generated and Mathematics engine execution is present."
```

Interpretation:
- OpenAPI must report 27 accepted values: 25 dedicated subject names plus
  `general` and `science`.
- `/api/health` must report 25 registered engines, no missing modules and
  `engine_architecture.status = ready`.
- A successful lesson response alone is insufficient. The response's
  `engine_execution.executions` must contain a successful entry whose
  `subject` is the selected dedicated subject.
- If OpenAPI still reports 13 values, Render is not serving the commit that
  contains the 25-subject API schema. If OpenAPI is correct but the lesson
  response lacks a matching subject execution, capture the response JSON and
  Render logs; do not treat the AI-generated lesson as proof of engine routing.
- Repeat the POST with another subject only after the Mathematics check passes.
  Use no Authorization header for Guest Mode. Separately test authenticated
  requests with a valid token and invalid-token rejection; never use an invalid
  token to test guest fallback.
- Record the Render deployment's resolved commit SHA alongside these results.
  GitHub CI passing does not establish which commit Render is serving.
