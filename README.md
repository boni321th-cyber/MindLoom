# MindLoom

MindLoom is an adaptive learning workspace with a chat interface, a teaching board, and spoken lesson narration.

## Target engine architecture and current consolidation status

The required runtime routing is exactly three explicit subject adapters—Mathematics, Physics, and Chemistry—plus one shared Global Learning Engine for every other subject and language. The API dispatches those three subjects through adapters in `src/engines/subject_engines.py`; each adapter receives and delegates to the exact same injected `AIEngine` instance used by the request, so no duplicate model clients are created. All other supported subjects call that shared instance directly. Reusable deterministic operations are selected from the flat capability registry, not by creating additional subject engines.

**Consolidation is still in progress at the module level.** The runtime capability registry now imports deterministic operations from neutral `src/capabilities/` modules, including language processing and music analysis. The legacy `GlobalCore` compatibility API has also been changed: it no longer creates or caches one engine per subject; it routes operation IDs through the shared allowlisted capability registry and the shared reviewed-document RAG store. Subject labels are context/filter metadata, not engine instances. Some older domain-engine classes and their module files remain for compatibility and have not all been removed. The only explicit lesson-generation adapters remain Mathematics, Physics, and Chemistry, each delegating to the same injected AI core. Repository-wide removal of legacy classes is still pending.

Diagram rendering and language handling are shared capabilities, not standalone subject engines. A library listed in a catalogue or detected as installed is not proof that an adapter executed.

See `ENGINE_LIBRARY_STATUS.md` for the current adapter inventory and outstanding consolidation work.

## Strong shared reasoning core

The shared AI reasoning implementation is responsible for:
- Understanding the student's exact task and intent.
- Generating step-by-step explanations at beginner, intermediate, or advanced level.
- Checking assumptions and identifying missing information instead of silently guessing.
- Showing calculations with substitutions and units.
- Prompting an internal consistency audit for arithmetic, signs, units, proof steps, spoken explanation, and board content.
- Validating structured lesson JSON, graph expressions, diagram nodes, and diagram edges before returning content.
- Falling back across configured model choices and returning an explicit failure rather than inventing a lesson when generation fails.

A prompt-level self-check is a safeguard, not a formal proof that every model answer is correct. The benchmark below is intended to measure performance and expose weaknesses.

## Shared libraries and visual capabilities

Libraries are shared capabilities, not engines. The registered subject engines may use relevant tools from the common capability catalogue in `src/engines/tool_registry.py`. Selection is based on the requested operation and actual availability—not on creating a new engine for a subject. Package presence does not prove execution; a library is considered executed only when an implemented adapter returns a validated result.

Diagrams, SVG, plotting, OCR, speech, and data capabilities are shared. There is no separate Diagram Engine.

## 100 complex-topic live benchmark

The benchmark contains **100 complex prompts**:
- 34 Mathematics cases
- 33 Physics cases
- 33 Chemistry cases

Files:
- `benchmarks/complex_topics.json` — benchmark prompts and topic-specific required concepts.
- `benchmarks/run_complex_benchmark.py` — invokes the Mathematics, Physics, and Chemistry benchmark adapters, scores generated lesson structure and concept coverage, measures latency, and writes JSON + Markdown reports under `benchmark-results/`.
- `benchmarks/dataset_validation.py` — blocks benchmark execution unless all 100 prompts are unique, required concepts are present, and the subject distribution is exactly 34 Mathematics / 33 Physics / 33 Chemistry. Regression tests cover duplicate detection and invalid cases.

Run from the repository root:

```powershell
$env:GROQ_API_KEY="YOUR_GROQ_API_KEY"
python benchmarks/run_complex_benchmark.py
```

Optional smaller run:

```powershell
python benchmarks/run_complex_benchmark.py --limit 10
```

Scoring includes lesson structure, required-concept coverage, spoken explanation presence, and board-content presence. A fallback response is always a failure. The runner exits non-zero if any case fails.

**Important benchmark limitation:** the score is a heuristic screening metric. It does not mathematically prove numeric answers, scientific claims, or pedagogical quality. Human subject-expert review and exact expected-answer/unit checking are required before claiming factual accuracy. The benchmark must be run with a real Groq API key before publishing a pass rate. No benchmark result is claimed in this README.

## API behavior

- `GET /api/health` reports the three explicit subject adapters, the Global Learning Engine fallback, and provider configuration.
- `POST /api/lesson` routes Mathematics, Physics, and Chemistry through their explicit adapters. Biology, Geography, ICT, Statistics, Economics, Bangla, English, Electronics, Astronomy, Music, and other supported subjects use the Global Learning Engine. All paths share the same underlying AI reasoning implementation and validated capability executor.
- Non-conceptual deterministic operations are dispatched only through the allowlisted shared capability executor. Conceptual `domain_query` requests continue through global lesson generation and must not be sent to a calculator.
- `POST /api/voice` generates narration through the Edge-TTS `VoiceEngine`; quality and availability depend on the upstream service and network.
- The `VoiceEngine` validates generated MPEG frames before caching and validates cached files before reuse. Corrupt cache entries are discarded; invalid provider output returns an explicit voice-generation failure instead of a mislabeled audio file.
- Lesson-step audio is attached to the same board-step payload only after the file contains a complete MPEG audio frame (including ID3-prefixed streams); arbitrary non-empty bytes are not mislabeled as `audio/mpeg`. This is a structural container/frame check, not a full audio decode or proof of intelligibility.

## Student data, progress roadmap, and deployment foundation

The student-data foundation uses Supabase PostgreSQL in project `qegzcuofhstbywalmvxw`. The additive schema is versioned in `supabase/migrations/` and contains 13 supported subject labels for progress tracking (Mathematics, Physics, Chemistry, Biology, Geography, ICT, Statistics, Economics, Bangla, English, Electronics, Astronomy, and Music). These are learning categories routed through the single Global Learning Engine except for the three explicit Mathematics, Physics, and Chemistry lesson adapters. The 2026-12-15 migration widens subject constraints without creating additional engines. The schema contains:

- `student_profiles`: minimal profile preferences and grade band.
- `learning_sessions`: subject/topic/level and lesson completion.
- `assessment_attempts`: per-skill correctness, difficulty, response time, and a constrained error category. Raw free-text answers are not stored by this schema.
- `skill_mastery`: rolling attempts/correct counts and mastery score.
- `error_patterns`: recurring categories of errors by skill.
- `learning_recommendations`: review, practice, retest, or next-topic suggestions.

All six tables have Row Level Security enabled. Student-facing policies only permit a signed-in student to read their own rows; profile updates are also ownership-scoped. Learning records are intentionally not writable directly by browser clients. A trusted, authenticated backend must verify the student's Supabase access token and write using a server-side credential kept only in Render secret configuration. Never expose a Supabase service-role/secret key in browser code or any `NEXT_PUBLIC_*` variable. The profile trigger function's direct RPC execution is revoked from public client roles.

**Backend progress API implementation:** the FastAPI service now exposes:
- `POST /api/progress/sessions` — create a learning session.
- `POST /api/progress/attempts` — record a structured assessment result, update recent skill mastery, and count recurring error categories.
- `POST /api/progress/sessions/{session_id}/complete` — mark only the signed-in student's own session as completed.
- `GET /api/progress/roadmap` — retrieve the signed-in student's sessions, mastery, recurring errors, and pending recommendations.

Every endpoint requires a Supabase access token in the `Authorization: Bearer` header. The API verifies it against Supabase Auth's `/auth/v1/user` endpoint and derives the student ID from that verified identity; clients cannot choose another student's ID. The API uses the server-only Supabase secret key for database writes, so it must only exist in Render's secret environment and must never be sent to a browser. Mastery uses a rolling window of the 50 most recent attempts for that skill; the system does not label a student weak until at least three attempts exist and the rolling score is below 60%.

**Frontend progress experience:** the authenticated `/progress` page now displays lesson counts, skills and recorded answers, a same-grade comparative position when evidence thresholds are met, and per-skill diagnostic summaries. Students can save their grade through the authenticated backend. Position is not shown as a fabricated rank: a student needs at least 10 recorded attempts across at least 3 skills, and a comparison cohort needs at least 10 eligible students from the same grade. The API exposes only aggregate cohort size and the student's own rank/percentile; it does not expose classmates' names or scores.

**Weakness-analysis rules:** the roadmap combines mastery, recent answer history, recent-vs-previous accuracy, median response time when available, and recurring error categories (concept, formula, calculation, unit, reasoning, careless). It includes evidence-confidence labels and does not label a skill weak before 3 attempts. This is a diagnostic layer over recorded assessment data, not proof of a student's ability.

**Assessment flow status:** the authenticated `/practice` page now provides a two-question MCQ practice session for all 13 supported subject categories. It creates a learning session, submits each selected answer to `/api/progress/attempts`, displays the answer explanation, records response time, and marks the session complete after the final answer. The answer bank is currently a small static starter set (two questions per subject), not a curriculum-complete or AI-generated assessment bank. The main chat lesson UI still does not automatically generate and mark diagnostic questions. Live two-account isolation, email-confirmation UX, and full end-to-end browser testing remain outstanding.

### Render Blueprint and server configuration

`render.yaml` defines a Python web service using `uvicorn api.index:app`. The connected Render service is configured to deploy branch `fix/global-engine-routing-clarification` from this repository, with build command `pip install -r requirements.txt` and start command `uvicorn api.index:app --host 0.0.0.0 --port $PORT`. The configured service URL is `https://mindloom-6uy2.onrender.com`. Keep environment values in Render's secret/configuration UI; do not commit them:

- `GROQ_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY` (or legacy anon key for Auth user verification)
- `SUPABASE_SECRET_KEY` (server-only `sb_secret_...` key for PostgREST writes; never expose to clients)
- `MINDLOOM_ALLOWED_ORIGINS` (comma-separated exact frontend origins)

The Render service has not been provisioned or deployed by this repository change. Confirm the Blueprint's service name, plan, region, and expected cost in Render before creating it.

### Hosting layout

- Vercel: Next.js frontend.
- Render: FastAPI service; `uvicorn[standard]` is included for the ASGI runtime.
- Supabase: Auth and PostgreSQL with RLS.

The Render service configuration and Supabase project are provisioned. The latest checked Render environment contained the Supabase URL, publishable key, and server secret key names; `GROQ_API_KEY` was not present at that check, so AI lesson generation remains unconfigured until the owner adds it directly in Render. The live deploy and browser-based student signup flow still require separate verification. Configure `MINDLOOM_ALLOWED_ORIGINS` to the exact deployed Vercel origin. Do not put secrets in GitHub, client bundles, screenshots, or chat messages.

## Frontend and teaching board

- `app/page.tsx` contains the chat and lesson-board experience.
- `app/globals.css` contains responsive layout and board styling.
- Board content is progressively revealed while narration plays.
- The current voice backend is Edge-TTS. Exact word/phoneme timestamp synchronization is not yet implemented; board reveal timing is not guaranteed to align word-for-word with audio.

## Local verification

Use the committed npm lockfile so local installs match CI:

```powershell
pip install -r requirements.txt
python -m unittest discover -s tests -v
python benchmarks/run_complex_benchmark.py

# Frontend: install exact locked dependencies, then verify Next.js
npm ci
npm ls next
npm run dev
# In a separate terminal, run the production build:
npm run build
```

If PowerShell reports `'next' is not recognized` or Node cannot find `node_modules/next/dist/server/lib/start-server.js`, the local dependency installation is missing or incomplete. From the repository root, run:

```powershell
if (Test-Path .\\node_modules) { Remove-Item .\\node_modules -Recurse -Force }
npm cache verify
npm ci
npm ls next
npm run dev
```

Do not delete `package-lock.json`; `npm ci` uses it to install the exact Next.js version declared by this repository. A successful source update is not proof of a successful local build, live benchmark, browser test, or production deployment. Report those results only after running them in the target environment.

## Strict future-change acceptance criteria

- [ ] Exactly Mathematics Engine, Physics Engine, and Chemistry Engine exist.
- [ ] No fourth subject engine, hidden agent, or subject-specific pipeline is added.
- [ ] All three engines reuse the shared reasoning core and capability registry.
- [ ] Tool execution is only claimed when an actual adapter result is available and validated.
- [ ] The 100-topic live benchmark is run and its JSON/Markdown reports are reviewed.
- [ ] Numerical answers, formulas, units, and scientific facts receive expert or deterministic expected-answer checks.
- [ ] Frontend build, API tests, voice tests, and browser QA are run separately and reported honestly.


## Student authentication and progress integration

The Next.js 15 frontend now includes a Supabase SSR authentication foundation:
- Email/password student sign-up and sign-in at `/login`.
- PKCE email confirmation callback at `/auth/callback`.
- Cookie-based server sessions refreshed by `middleware.ts`; protected app pages redirect unauthenticated visitors to sign-in.
- A sign-out control in the learning workspace.
- Same-origin `/api/progress/*` proxy routes forward the signed-in student's bearer token to the FastAPI progress endpoints. The service-role key is never included in frontend code.

### Required frontend environment variables

Set these in the Vercel project (and in `.env.local` for local development):
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
- `MINDLOOM_API_URL` — the base URL of the deployed FastAPI service, without a trailing slash.

The Supabase Auth URL configuration must allow the app's `/auth/callback` URL for both local development and the deployed domain. Email confirmation behavior follows the Supabase project's Auth settings.

The progress proxy is implemented. The workspace creates a learning session when a supported lesson is generated and marks it complete when narration reaches the final step. The `/progress` dashboard reads the personal roadmap, grade cohort position, and weakness diagnostics. Interactive diagnostic-question delivery and automatic attempt recording are not yet wired into the chat UI. No live sign-up, email confirmation, Vercel environment, or Render API request has been verified yet.


### Student position and diagnostic interpretation

- `POST /api/progress/profile` saves the student's grade level against the verified account.
- `GET /api/progress/position` computes an overall mastery comparison within the same grade only. It requires at least 10 attempts across 3 skills for the student and at least 10 eligible students in the cohort. Otherwise it returns a reason explaining why no rank is shown.
- `GET /api/progress/roadmap` includes per-skill weakness diagnostics, recent accuracy movement, median response time when present, repeated error type, confidence level, and a next action.
- The Mathematics, Physics and Chemistry adapters share one `AIEngine` but now select different domain-specific quality rubrics for proof/calculation checking, SI units/dimensional reasoning, and chemical formula/reaction conservation.
- Automatic assessment generation, marking, and submission from the lesson UI remain unfinished. An empty diagnostic panel is not proof of strong performance.


### Student progress security tests

`tests/test_progress_security.py` adds regression coverage for the student-data trust boundary:
- Missing, malformed, oversized, expired, and identity-less bearer tokens are rejected.
- Auth verification uses the Supabase publishable key and asks Supabase Auth to validate the supplied access token.
- The server-side database secret is sent only as the PostgREST `apikey` header, never as a bearer token.
- These are mocked boundary tests; they do not replace a real two-account isolation test against Supabase.


### Assessment API ownership regression

The progress security suite also verifies that an assessment attempt cannot be attached to a learning session owned by another student. The backend performs an explicit session lookup scoped by both the session ID and the verified student's ID before inserting the attempt. This is a mocked regression test; production account-to-account isolation still needs an end-to-end test.


Assessment integrity is additionally enforced server-side: when an attempt references a learning session, the backend checks that the session belongs to the verified student and that the submitted subject and topic key exactly match the session metadata. A mismatch is rejected with HTTP 409 before an assessment row is inserted. Regression tests cover both cross-student session attachment and same-student subject/topic mismatches.


Practice completion recovery: after the final answer is saved, the UI now treats answer persistence and session completion as separate steps. If the completion request fails, the saved answer is not submitted again; the student can retry only the session-completion request. This avoids duplicate assessment attempts caused by retrying the final answer after a transient completion failure.


Practice misconception classification: each starter MCQ now carries an explicit per-option error category for incorrect choices (concept, formula, calculation, or unit). The client submits that mapped category with the attempt, so the existing private error-pattern and recommendation pipeline can distinguish common mistake types instead of recording every wrong answer as `other`. Correct answers send no error category. These mappings are authored heuristics for the current two-question-per-subject starter bank; they are not AI-inferred diagnoses and the bank is not yet a complete NCTB/SSC curriculum bank.


## Guest lesson access and bearer-token validation

The Render FastAPI `POST /api/lesson` endpoint permits a guest request when no
Authorization header is supplied. Guest lesson generation is ephemeral: it
does not create a learning session, progress row, assessment attempt, or
student identity record. Signed-in requests that include a bearer token must
first pass Supabase Auth verification. Invalid or expired supplied tokens
return HTTP 401 and are never silently treated as guest access. These rules
are covered by mocked regression tests in `tests/test_vercel_api.py`; they
do not replace a live Supabase account test or a live Groq lesson-generation
test.
