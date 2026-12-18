# MindLoom User

MindLoom User uses a Next.js frontend and FastAPI backend. The FastAPI entry point remains Vercel-compatible, and a Render web-service Blueprint is provided for a dedicated backend deployment.

## Application architecture

- **Frontend:** Next.js 15 / React 19, rooted at `app/`.
- **Backend:** FastAPI entry point at `api/index.py`.
- **API routing:** Vercel rewrites `/api/*` to the FastAPI function.
- **Student workspace:** A full-screen Next.js teaching workspace provides the left-side chat/composer and a large step-by-step teaching board.
- **Legacy runtime:** Streamlit entry points, UI modules and the separate Streamlit dependency file have been removed. Next.js is the only supported frontend.
- **Deployment source:** `main` is now the Next.js + FastAPI deployment branch.

## Vercel project configuration

Use these settings for this repository:

- Repository: `boni321th-cyber/MindLoom-user`
- Production branch: `main`
- Root directory: `./`
- Framework preset: Next.js
- Install command: `npm install`
- Build command: `npm run build`
- Output directory: leave the Next.js default.

The deployment uses the explicit Next.js framework preset and the FastAPI function rewrite. No Streamlit entry point or runtime dependency is included.

## Environment variables

Configure secrets in the Vercel project settings; never commit them to Git:

- `GROQ_API_KEY` — required when using the Groq-backed AI provider.
- `MINDLOOM_ALLOWED_ORIGINS` — comma-separated allowed frontend origins for the API. Set this to the deployed site origin.

## Local development

Install dependencies and run the frontend:

```bash
npm install
npm run dev
```

Run the FastAPI application separately when developing the backend:

```bash
pip install -r requirements.txt
uvicorn api.index:app --host 0.0.0.0 --port 8000
```

## Migration safety

Before replacing the old `main` branch, its previous head was preserved in:

`backup/main-before-nextjs-replacement-2026-12-16`

This backup is retained for recovery and historical reference.

## Engine architecture policy

MindLoom has **25 dedicated subject engines**: Mathematics, Physics, Chemistry,
Biology, Geography/Environment, Computer/ICT, Economics, Statistics, Electronics,
Astronomy, English, Bangla, Music, History, Computer Science, Business & Management,
Accounting & Finance, Psychology, Sociology & Anthropology, Political Science,
Philosophy & Ethics, Law, Engineering, Health & Sports Science, and Arts & Design.
The shared Global AI Engine handles general and cross-domain science requests.

Each subject engine owns its domain-specific capabilities and reviewed source
knowledge lifecycle. Shared arithmetic, symbolic mathematics, graphing,
diagrams, document parsing and OCR remain global reusable capabilities; a
diagram or visualization tool is never a separate subject engine. Engines are
loaded lazily, and optional scientific packages must not be imported or
installed during API startup.

## Student data and security

Student data is stored in Supabase with Row Level Security. Use only publishable
keys in browser code; service-role/secret keys must remain server-side. Admin
authorization must use trusted server-side roles, never user-editable metadata.

## Benchmarking

The live lesson benchmark covers 190 ephemeral prompts across all 25 registered subject contexts (10 prompts for each of the original ten contexts and 3 for each of the additional fifteen). It requires the GitHub Actions secret `GROQ_API_KEY`. It exercises the shared lesson generator, not each subject engine implementation; a valid structured response is not verified factual accuracy.

## Supabase migration and environment

The student-data access hardening migration is tracked at
`supabase/migrations/20261216041131_mindloom_rls_access_hardening.sql`.
It removes anonymous table privileges, limits authenticated student writes to
their own profile/session/activity rows, and reserves assessment, mastery,
weakness, recommendation and admin-table writes for trusted server-side code.

Copy `.env.example` to `.env` for local configuration. Configure production
values in the hosting provider's environment settings. Never commit real
provider keys. The browser must never receive a Supabase service-role or secret
key.

A second database migration, `supabase/migrations/20261216041230_mindloom_admin_foreign_key_indexes.sql`, adds indexes to the admin audit and platform-settings foreign keys.

## Supabase authentication and student progress

The Next.js frontend uses the pinned `@supabase/supabase-js` package for
email/password sign-up, sign-in, session refresh and sign-out. It uses only the
browser-safe publishable key. The API validates each bearer access token with
Supabase Auth before using the student's JWT against PostgREST; RLS remains the
row-ownership boundary.

Authenticated lesson requests save a `learning_sessions` row and a
`lesson_started` event. The student dashboard reads the student's own profile,
sessions, skill mastery, error patterns and recommendations. Students can mark
their own sessions complete. Assessment and mastery records remain trusted
server-only; this implementation does not invent scores from lesson generation.

## Admin authorization

The admin API requires a verified Auth user with server-managed
`app_metadata.role = "admin"`. It never trusts user-editable `user_metadata`.
Admin overview queries additionally require the server-only
`SUPABASE_SECRET_KEY` (or legacy `SUPABASE_SERVICE_ROLE_KEY`) on the backend
host only. Grant the app_metadata role only through a trusted Supabase
administrator workflow; refresh the user's session after the change. Missing
role or server key fails closed.

## Environment variables

- Next.js/Vercel: `NEXT_PUBLIC_SUPABASE_URL`,
  `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`.
- FastAPI: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`.
- Admin-only FastAPI secret: `SUPABASE_SERVICE_ROLE_KEY`.
- Existing AI/CORS: `GROQ_API_KEY`, `MINDLOOM_ALLOWED_ORIGINS`.

Configure Auth email confirmation and production redirect URLs in the Supabase
Auth dashboard. Never commit secrets or expose service-role keys in browser
code. The 190-prompt live AI lesson benchmark remains a separate manual workflow.

A follow-up migration, `supabase/migrations/20261216043000_mindloom_general_subject_sessions.sql`,
allows the shared Global AI Engine's general-topic lessons to be stored without
mislabeling them as a specific subject.

The learning-session record also stores the generated lesson body as bounded
JSONB (`lesson_content`, maximum 256 KiB) so a student's actual lesson—not
only its title and timestamp—persists with their session. The student owns
and can read that row under the existing RLS policy.

The lesson-content migration is tracked at
`supabase/migrations/20261216043500_mindloom_persist_lesson_content.sql`.
It adds bounded JSONB storage for the actual generated lesson in each student
session and grants authenticated users insert access only to that additional
session column, with row ownership still enforced by RLS.

For the existing Render backend, the API accepts either
`SUPABASE_SERVICE_ROLE_KEY` or the existing server-only
`SUPABASE_SECRET_KEY` name for privileged admin queries. Neither belongs in
the browser.

## Assessment, mastery and adaptive roadmap

Authenticated students can generate a five-question multiple-choice assessment
from the lesson they just completed. Questions are derived only from that saved
lesson. Correct answers and explanations stay in the server-only
`assessment_questions` table and are never sent to the browser before
submission. The API checks question ownership, expiry and one-time submission.

The `record_assessment_result` database function runs as SECURITY INVOKER and
is executable only by `service_role`. In one transaction it records the
attempt, updates cumulative skill mastery, increments categorized error
patterns for incorrect answers, and creates a pending practice/next-topic
recommendation based on mastery thresholds. Students cannot call this function
or read the answer-key table directly. A generated AI quiz is still subject to
human subject review; a correct format is not a guarantee of factual accuracy.

Migration: `supabase/migrations/20261216050000_mindloom_assessment_mastery_pipeline.sql`.

## Granting the first administrator

After the intended account has completed Supabase email verification, an
operator can grant the role using the local-only script:

```bash
SUPABASE_URL="https://<project-ref>.supabase.co" \
SUPABASE_SERVICE_ROLE_KEY="<server-only-secret>" \
python scripts/grant_admin.py "the-admin-account@example.com"
```

The script updates server-managed `app_metadata.role`, matches the exact
email, and never exposes the key to the browser. Sign out and sign in again
after the role change so the JWT includes the refreshed claim. Do not commit
the secret or run this script in a public web endpoint.

The follow-up migration `supabase/migrations/20261216050500_mindloom_adaptive_recommendations.sql`
keeps roadmap recommendations aligned with changing mastery: low mastery prompts
practice; once the learner improves, the low-mastery recommendation is completed;
and sustained mastery can produce a next-topic recommendation.

## Vercel deployment preflight

The GitHub Actions workflow now installs the exact API requirements and imports
`api.index:app` before running the unit tests. It verifies that the FastAPI
entry point exports the health, lesson, progress and assessment routes, so
Python import or missing-route failures are caught before relying on a Vercel
deployment. The Next.js production build runs as a separate CI job.

A successful CI build is not the same as a live Vercel deployment. The Vercel
project must be linked to this repository with `main` as its production branch,
and production environment variables must be configured in Vercel. The Vercel
account currently has no visible project for this repository; project creation
was denied by the connected Vercel account's permissions. Do not mark production
deployment complete until a Vercel deployment reaches READY and the live
`/api/health` endpoint confirms the configured AI and Supabase services.


## Teaching workspace

The production frontend is a responsive, full-screen learning workspace. The left
sidebar contains the student question composer, Supabase authentication and
learning progress. The remaining screen is the teaching board. Lesson steps are
revealed progressively from top to bottom; playback can be paused, resumed,
stepped manually or adjusted for writing speed. Browser speech synthesis reads
the current step when playback is active. Lesson generation continues to use
the authenticated FastAPI `/api/lesson` route, and the existing progress,
completion and assessment APIs remain connected.

The Streamlit runtime has been removed from the active repository: there is no
`streamlit_app.py`, `requirements-streamlit.txt` or `src/ui/` Streamlit
adapter. Install only `requirements.txt` for the Python API. Do not add a
second frontend runtime to the Vercel deployment.


## Blank board and chat controls

The teaching canvas is intentionally blank before a lesson starts: the empty-state
title, onboarding copy, sample-topic chips and decorative math symbol are not
rendered on the board. The board expands to the full available viewport when the
chat panel is closed. Sending a non-empty lesson request closes the chat panel
automatically; the board's accessible menu button lets the learner open or close
the chat manually at any time. The chat panel can be reopened even after a lesson
has started.

Guest AI lesson generation works without a Supabase session. Only signed-in students can save lesson history, progress, completion and assessment data. The browser client
uses the public publishable key and PKCE session flow; sign-up, sign-in, email
verification handling, session refresh and sign-out are provided by Supabase Auth.
The API receives the user's access token for protected progress, completion and
assessment operations. Configure `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in the hosting environment. The
current public Supabase project URL is supplied by `next.config.ts` by default;
`NEXT_PUBLIC_SUPABASE_URL` remains available as an optional override. Configure
email confirmation plus the production redirect URL in Supabase Auth settings.


## Minimal chat sidebar

The chat panel uses a minimal, Google-inspired layout: the decorative “M” tile,
workspace subtitle, onboarding headline/instructions, question label, example
prompt, long send-button copy, Supabase setup warning and privacy footer have
been removed from the visible workspace. The composer is a compact rounded
message field with a send-arrow control. Sidebar visibility is controlled by a
hamburger menu in the sidebar header and by the same hamburger control on the
board when the sidebar is closed; no cross-shaped close icon is used.

Supabase authentication logic remains in place. If the browser-safe Supabase
URL or publishable key is missing, the sidebar now displays a visible setup
notice instead of silently hiding the account area. This notice is not a working
sign-up form: account creation and sign-in become available only after the
deployment receives NEXT_PUBLIC_SUPABASE_URL and
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY and is rebuilt. The connected Supabase
project exists and is healthy, but the currently connected Vercel team exposes
no project linked to this repository, so its production environment variables
could not be configured from the available Vercel connection. Do not claim
production authentication is live until the correct Vercel project is linked,
the publishable key is configured, and a real email-verification/sign-in test
passes. The Supabase service-role key must remain server-side and must
never be placed in a NEXT_PUBLIC variable.


## Footer chat composer and compact subject menu

The chat sidebar header contains only the MindLoom brand and menu control. The message
composer is anchored at the bottom of the sidebar, while the account and learning-progress
area scrolls independently between the header and footer. A small subject dropdown sits
below the composer at the bottom-left; clicking it opens the complete subject list.
The visible subject names contain no engine or implementation labels. The selected
subject is submitted to the FastAPI lesson endpoint and takes precedence over automatic
subject detection. All registered dedicated subjects are dispatched to their matching engines; the shared Global AI handles general and cross-domain science questions.


## Supabase API key header compatibility

The browser uses the publishable key as its `apikey` value and sends the
signed-in student's Auth access token as `Authorization: Bearer <user-jwt>`.
The FastAPI backend uses the server-only `SUPABASE_SECRET_KEY` only in the
`apikey` header for privileged PostgREST requests. A modern `sb_secret_...`
key is not a JWT and must never be sent as a Bearer token. This keeps the
student JWT and server privilege boundary separate.

The current Supabase project URL has a public build-time fallback in
`next.config.ts`; `NEXT_PUBLIC_SUPABASE_URL` can still override it. The
publishable key remains configured using the existing
`NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` variable name. Never put the secret key in a
`NEXT_PUBLIC_*` variable.


## API authentication boundary hardening

The `/api/lesson` endpoint allows requests with no Authorization header as guest lessons; these are never saved to student records. If an Authorization header is supplied, the API validates the Supabase Auth bearer token and rejects malformed or invalid credentials rather than falling back to guest mode. Bearer scheme matching is case-insensitive, and token values containing whitespace or exceeding the configured length bound are rejected. Empty questions continue to fail request validation.

Regression tests cover unauthenticated access, non-Bearer credentials,
case-insensitive Bearer handling, and passing the verified student identity to
the lesson handler. This aligns the API implementation with the existing
authenticated-workspace and student-data security policy.


## Subject engines and optional scientific toolchain

The twenty-five subject engines are registered in `src/engines/global_core.py`.
The original thirteen engine implementations remain intact; twelve broad academic domains are added as independent source-gated domain engines.
The selected subject in the workspace is dispatched to its matching engine. The shared Global AI remains available for general and cross-domain science questions.

The following integrations are optional and must be enabled only behind lazy,
capability-specific adapters after platform, version, licence and runtime tests:
- Mathematics: SymPy, mathjs, Z3, NumPy, SciPy; Matplotlib, Plotly, JSXGraph,
  GeoGebra and Manim.
- Physics: Pint, Pymunk; Matter.js, PhET and VPython.
- Electronics: PySpice and Schemdraw.
- Chemistry: RDKit, ChemPy and Cantera; 3Dmol.js and PubChem API.
- Biology: Biopython and scikit-bio; Mol* and Three.js.
- Geography/Environment: GeoPandas, Cartopy and Open-Meteo API; Folium,
  Leaflet and OpenStreetMap.
- Astronomy: Astropy and Skyfield; Stellarium Web.
- English: spaCy, NLTK and LanguageTool; CMUdict and espeak-ng.
- Bangla: BNLP and Bangla Academy resources; Bengali Tesseract/EasyOCR,
  MMS-TTS and Whisper.
- Economics: pandas, statsmodels and World Bank API; Plotly and Vega-Lite.
- Statistics: SciPy.stats and scikit-learn; Altair and Seaborn.
- Computer/ICT: Pyodide/JupyterLite sandbox; Python Tutor and Blockly.
- Music: music21 and pretty_midi; Tone.js.

A library name in this catalogue is an integration target, not a claim that the
package is installed, licensed for every use, or already used in production.
Browser JavaScript tools, external APIs and local Python packages need separate
adapters and runtime policies. Diagrams are global shared tools.

### Voice provider direction

Edge TTS remains the current voice provider. Piper is a candidate optional
self-hosted/local provider for lower-latency or offline narration, not an
automatic replacement. Piper's engine is GPL-3.0-or-later; each voice model
has its own training-data licence and provenance chain. Check the exact
Bengali/English voice model card, commercial rights, pronunciation quality,
latency, memory and CPU usage before deployment. A separate worker/service is
preferred over loading large ONNX voice models inside the Vercel API function.


## Twenty-five subject engines and Render backend

Twelve new broad academic engines have been added while preserving the original
thirteen: History, Computer Science, Business & Management, Accounting & Finance,
Psychology, Sociology & Anthropology, Political Science, Philosophy & Ethics,
Law & Legal Studies, Engineering, Health & Sports Science, and Arts & Design.

All 25 engines are registered lazily and exposed through the FastAPI request
schema and student-session subject allowlist. Each new engine currently has
source-gated `domain_query` and `knowledge_search` capabilities. No fixed
curriculum, chapter list, topic seed or dummy knowledge has been added. New
source passages remain pending until a reviewer, rationale and approval decision
are explicitly recorded. This is a foundational routing/retrieval layer, not
a claim that these twelve domains are already complete expert systems.

For Render, start with one FastAPI web service. Move long-running CPU/memory
work such as document processing, offline TTS or scientific simulations to
separate background workers when measured workload requires it. Keep secrets
in environment variables and install optional scientific packages only in the
runtime or worker image that needs them.


## Render FastAPI deployment

A Render Blueprint is provided in `render.yaml`. It creates one Python 3.12
FastAPI web service, installs the API requirements, starts Uvicorn on Render's
assigned `PORT`, and checks `/api/health`. Configure `GROQ_API_KEY`,
`SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (only if admin
operations are needed), and `MINDLOOM_ALLOWED_ORIGINS` as Render environment
variables. Never commit their values.

After the Render service is deployed, set
`NEXT_PUBLIC_API_BASE_URL=https://YOUR-RENDER-SERVICE.onrender.com` in the
frontend's build environment and set `MINDLOOM_ALLOWED_ORIGINS` on Render to
the exact deployed frontend origin(s), then redeploy both services. The
frontend keeps relative API routing when this variable is empty, preserving
the existing Vercel API fallback. Render's free web service can sleep when
idle, so expect cold-start delay; use an always-on plan for production latency
requirements. Background workers are intentionally not provisioned until
there are measured long-running jobs and a queue contract.


## Detailed implementation record — 16 December 2026

This section records the repository work completed in the current engine and
Render preparation batches. It distinguishes registered architecture from
fully implemented subject expertise.

### Subject engine registry and routing

- Preserved the original thirteen engine modules:
  `mathematics_engine.py`, `physics_engine.py`, `chemistry_engine.py`,
  `biology_engine.py`, `geography_engine.py`, `ict_engine.py`,
  `economics_engine.py`, `statistics_engine.py`, `electronics_engine.py`,
  `astronomy_engine.py`, `english_engine.py`, `bangla_engine.py`,
  and `music_engine.py`.
- Added twelve independent modules:
  `history_engine.py`, `computer_science_engine.py`,
  `business_management_engine.py`, `accounting_finance_engine.py`,
  `psychology_engine.py`, `sociology_anthropology_engine.py`,
  `political_science_engine.py`, `philosophy_ethics_engine.py`,
  `law_engine.py`, `engineering_engine.py`,
  `health_sports_science_engine.py`, and `arts_design_engine.py`.
- Updated `src/engines/global_core.py` to register all 25 engines through
  lazy factories. Optional science packages are not imported during registry
  creation or API startup.
- Updated `src/engines/question_router.py` so all 25 subjects are accepted and
  described in the routing contract. Conceptual questions route to the selected
  domain's `domain_query`; missing calculation inputs are not invented.
- Updated `api/index.py` request validation, selected-subject dispatch and
  student-session subject allowlist for the 25 domains.
- Kept general and cross-domain science on the shared Global AI path.
  Diagram/graph/OCR/document/voice capabilities remain shared tools, not
  separate subject engines.
- Fixed the shared RAG subject normalization so Computer Science documents
  remain in the `computer_science` scope rather than being silently mapped
  into the separate Computer/ICT scope.

### Evidence and knowledge handling

- Every new domain engine inherits the shared source-grounded capability
  contract: `domain_query` and `knowledge_search`.
- Imported source passages start pending; a passage is not retrieved until a
  reviewer, decision and rationale are recorded.
- Source title, locator, content digest and review metadata are preserved for
  citation. Retrieval overlap is not treated as proof of factual truth.
- The repository contains no preloaded subject chapters, fixed topic banks or
  dummy curriculum added by these batches. Test-only text is temporary and
  isolated in unit tests.
- The twelve newly added domains are currently routing/retrieval foundations.
  They are not yet complete subject expert systems and do not yet have all
  domain-specific scientific adapters or evaluated teaching capabilities.

### Library and dependency work in this batch

Added separate optional dependency manifests under `requirements-optional/`:

- `science-core.txt`: SymPy, NumPy, SciPy, Pint, Pymunk, Z3 Solver.
- `chemistry.txt`: ChemPy, Cantera, RDKit.
- `biology.txt`: Biopython, scikit-bio, Biotite.
- `data-analytics.txt`: pandas, statsmodels, scikit-learn, NetworkX, Pingouin.
- `language-nlp.txt`: spaCy, NLTK, RapidFuzz, LanguageTool.
- `documents-ocr.txt`: pypdf, python-docx, python-pptx, openpyxl, Pillow,
  pytesseract.
- `visualization.txt`: Matplotlib, Plotly, Altair, Seaborn, Schemdraw.
- `audio-worker.txt`: edge-tts, faster-whisper, soundfile, librosa.
- `astronomy.txt`: Astropy, Skyfield.
- `music.txt`: music21, pretty_midi.
- `embedding-worker.txt`: sentence-transformers, qdrant-client, rank-bm25.
- `engineering.txt`: PySpice, PyBullet.
- `geospatial.txt`: GeoPandas, Shapely, Rasterio, Cartopy, xarray.
- `computer-vision.txt`: OpenCV, scikit-image, EasyOCR.
- `accessible-content.txt`: markdown-it-py, Bleach, Beautiful Soup.

These manifests are optional dependency groups, not automatic installations.
The base `requirements.txt` remains deliberately small for Render. Native
packages, speech models, OCR binaries, ngspice and embedding models need their
own compatible worker image, licence checks and resource measurements.

See [docs/LEARNING_LIBRARY_CATALOG.md](docs/LEARNING_LIBRARY_CATALOG.md) for
the complete subject-by-subject library catalogue, learning outcomes,
implementation status, guardrails and acceptance criteria. The catalogue also
covers browser-only tools such as Pyodide, JupyterLite, Blockly, math.js,
Three.js, Leaflet, Tone.js and interactive science visualizers; these do not
belong in Python requirements files.

### Commands for optional groups

From the repository root on Windows PowerShell, install only the group needed
for the local worker being developed:

```powershell
python -m pip install -r requirements-optional/science-core.txt
python -m pip install -r requirements-optional/documents-ocr.txt
```

Do not install every group into the Render API service. After an adapter is
implemented, add a locked, tested worker image and CI job for that specific
group. The manifests added in this batch have not been collectively installed
or runtime-benchmarked, so they are not labelled production-ready. The CI unit-test
job installs the science-core group to exercise the new SciPy inferential-statistics
adapter; the remaining groups still require their own worker-image validation.

### Render backend preparation

- Added `render.yaml` for a Python 3.12 FastAPI web service with Uvicorn,
  Render's assigned `PORT`, and `/api/health` health check.
- Added Uvicorn to the base API `requirements.txt`.
- Added configurable `NEXT_PUBLIC_API_BASE_URL` support to the Next.js
  frontend. When set, API requests can target the Render service; when empty,
  existing relative API routing remains available.
- Documented `GROQ_API_KEY`, Supabase server-side keys and
  `MINDLOOM_ALLOWED_ORIGINS` as host environment variables.
- Render has **not** been deployed or connected to the live frontend by this
  repository change. Create the Render service from the Blueprint, configure
  secrets and CORS origins, set the frontend API base URL, then test health,
  authenticated lesson generation, progress and assessment end-to-end.
- Render's local filesystem is not a durable shared database by default.
  The SQLite RAG store must be moved to managed persistent storage (preferably
  the existing managed Postgres/Supabase stack or a managed vector service)
  before relying on it across restarts or multiple instances.
- Keep CPU/memory-heavy OCR, speech, embeddings, code execution and scientific
  simulation in separate background workers once a real queue and job-status
  contract are in place. Do not create idle workers without measured need.

### Verification policy

- Unit tests cover the 25-engine registry, lazy routing, aliases, source-review
  gate, deterministic capabilities in the original engines, and shared RAG
  behavior.
- The Statistics engine exposes a lazy SciPy one-sample t-test capability with
  confidence interval, degrees of freedom, effect-size context and explicit cautions
  about sampling assumptions and p-value interpretation. Its router contract and
  unit test are included; SciPy is installed through the optional science group
  in CI, not in the Render base environment.
- The live 100-prompt Groq benchmark is a separate manual workflow requiring
  `GROQ_API_KEY`. A skipped benchmark is not a pass.
- Only the science-core optional group is installed in the unit-test job; the
  remaining optional groups need their own dependency/runtime tests before any
  adapters using them are called integrated.
- A successful GitHub Actions run does not itself prove Render or Vercel
  production deployment. Live health and student-flow tests are still required.


## Optional library runtime readiness (2026-12-16)

The API health response now includes `optional_library_readiness`, an inventory
of Python modules declared by the 15 optional dependency groups. The inventory
uses `importlib.util.find_spec` only: it does not import heavy/native packages,
download model weights, call external APIs or execute student code. It reports
package discoverability and suggested worker placement by group.

**Important:** a discoverable package is not proof that an engine adapter is
integrated or that the package works in production. Native DLL/system-library
compatibility, model/data availability, licensing and numerical validation
remain separate checks. Browser libraries and external services are documented
but are not assessed by Python module discovery. Keep optional stacks off the
Render API service unless a measured need justifies them.

Implementation and validation details:
- `src/engines/library_readiness.py`: package inventory and subject filtering.
- `tests/test_library_readiness.py`: inventory, filtering and fail-closed tests.
- `docs/OPTIONAL_LIBRARY_READINESS.md`: operational policy and extension steps.
- No fixed chapters, topics or seeded knowledge were added.


## Advanced learning and multimodal systems (2026-12-16)

Added five isolated optional dependency groups beyond the original 15:

- `learning-science.txt`: pyBKT and River for evidence-based knowledge tracing
  and incremental learning analytics from real, consented learner events.
- `multimodal-models.txt`: Transformers, Datasets, Evaluate, Accelerate, timm,
  Safetensors and Hugging Face Hub for isolated model experimentation.
- `animation-rendering.txt`: Manim, CairoSVG and svgwrite for rendered
  mathematical/scientific animations and vector graphics.
- `notebook-sandbox.txt`: JupyterLab, ipykernel, nbformat and jupyter-client
  for interactive programming in isolated ephemeral environments.
- `readability-accessibility.txt`: textstat, regex, python-bidi and Unidecode
  for reading-complexity heuristics and multilingual text handling.

Added `GET /api/health/libraries` with optional canonical subject filtering.
It reports Python module discoverability without importing heavy packages.
It does not certify adapter integration, model quality, native runtime
compatibility, license rights or production readiness.

The Render API remains lightweight. PyTorch, Manim system dependencies,
notebook execution and other heavy workloads belong in separately tested
workers. Student code must run in an isolated sandbox with no production
secrets and strict resource/network controls.

See `docs/ADVANCED_LEARNING_TOOLING.md` and the updated
`docs/LEARNING_LIBRARY_CATALOG.md` for architecture, deployment boundaries,
learning value, safeguards and verification policy. No fake student histories,
fixed chapters, sample curriculum or pretrained weights were added.


## Shared learning-science capability

A consent-gated pyBKT adapter is available at `src/engines/learning_analytics.py`. It accepts caller-supplied pseudonymous learner events and opaque skill IDs, validates cohort coverage and event ordering, fits a cohort model, and returns the latest mastery-state and predicted-response probabilities. It is shared across subject domains, not a 26th subject engine. No fixed curriculum, topic, synthetic learner history or sample knowledge is stored in the repository.

Install `requirements-optional/learning-science.txt` only in a dedicated, isolated worker. The adapter does not run inside the public API, connect to Supabase, persist learner events, or automatically change learning paths. The caller remains responsible for consent, authorization, data deletion, retention and pseudonymization. See `docs/SHARED_LEARNING_ANALYTICS.md`.


### Online response-shift monitoring

The shared learning-science adapter also exposes `OnlineResponseDriftMonitor`, a River ADWIN-backed, in-memory monitor for one pseudonymous learner + opaque skill response stream. It reports observed accuracy/error rate and statistical response-distribution shift alerts. Alerts do not prove forgetting or identify causes. State is not persisted and the caller owns consent, lifecycle, authorization and retention. See `docs/SHARED_LEARNING_ANALYTICS.md`.


### Held-out prediction calibration

The shared learning-analytics module exposes
`evaluate_prediction_calibration` for consented, caller-supplied held-out
probability forecasts. It reports Brier score, log loss, equal-width reliability
bins and expected calibration error. The caller must explicitly confirm
out-of-sample provenance; this is a contract, not an independently verified
guarantee. Do not evaluate pyBKT in-sample predictions as unbiased calibration.
The evaluator stores nothing and is not a public API endpoint. See
`docs/SHARED_LEARNING_ANALYTICS.md`.


### Source-review authorization hardening

The source-grounded engine now fails closed for passage review. A reviewer
name alone is not trusted: approval/rejection requires a trusted server-side
`reviewer_authorizer` callback that explicitly returns `True`. Missing or
failing authorization keeps the passage pending. No public approval route or
client-side trust path was added; authenticated reviewer integration remains
a separate requirement. See
`docs/SUBJECT_FIRST_ENGINE_ARCHITECTURE.md`.


The Geography engine now forwards an optional trusted reviewer-authorization
dependency to the shared source-grounded base. Its default remains deny-all;
the unit test uses an isolated test-only authorizer. This repairs the
authorization-policy integration regression without reopening unauthenticated
source approval.


## Subject engine capability audit (2026-12-16)

MindLoom currently registers 25 dedicated subject engines. Registration is not
the same as expert-level coverage. The audited inventory and exact implemented
capability IDs are documented in
`docs/SUBJECT_FIRST_ENGINE_ARCHITECTURE.md`. Eleven engines that previously
had only shared source-grounded retrieval now have one or more bounded,
deterministic domain tools. The other fourteen engines also have selected,
narrow capabilities. All 25 still require broader sector coverage, expert
validation and additional correctness tests; none should be described as a
complete expert system.

### Shared reviewer authorization injection

The source-grounded base now exposes a trusted server-side reviewer-policy
configuration method. `GlobalCore` can inject a subject-scoped authorization
callback into all lazily-created subject engines. The default remains
deny-all. The callback receives subject ID, reviewer, passage ID, decision and
rationale, and must return literal `True`. This is dependency injection only:
there is still no authenticated public approval route. See
`docs/SUBJECT_FIRST_ENGINE_ARCHITECTURE.md`.


## Computer Science Engine: Python static analysis

Added a deterministic `python_static_analysis` capability to the Computer
Science engine. It parses caller-supplied Python source into an AST without
importing or executing it, and reports syntax validity, structural metrics,
function-level cyclomatic complexity, imports, and selected sensitive API
calls (dynamic execution, shell/process execution, unsafe deserialization,
native-library loading and raw socket use).

The analyzer rejects empty/non-text and oversized source, bounds AST traversal
to 20,000 nodes, and limits detailed function/class listings. Findings are
review indicators, not proof of exploitability or a security certification.
It is not a code runner, linter replacement, dependency scanner, or sandbox.
No student source is persisted and no curriculum/topic/sample knowledge is
bundled. Tests cover valid/invalid syntax, complexity, sensitive-call detection,
input bounds and capability registration. See
`src/engines/python_static_analysis.py` and
`tests/test_python_static_analysis.py`.


## Statistics Engine: probability and hypothesis testing

Expanded the Statistics engine with two lazy SciPy-backed capabilities:

- `probability_distribution`: six discrete distributions (Bernoulli,
  binomial, geometric, Poisson, hypergeometric, negative binomial) and ten
  continuous distributions (uniform, normal, exponential, gamma, beta,
  log-normal, Weibull, chi-square, Student-t, F). Operations include PDF/PMF,
  log density/mass, CDF, survival, quantiles, moments and central intervals.
- `hypothesis_test`: one-sample/independent/paired t-tests, Mann–Whitney U,
  Wilcoxon, one-way ANOVA, Kruskal–Wallis, Shapiro–Wilk, chi-square goodness
  of fit/independence, Fisher exact and exact binomial tests.

Inputs are validated for parameter domains, finite numbers, sample sizes,
paired observations, contingency-table structure and alternative hypotheses.
T-test confidence intervals and degrees of freedom are returned when the
SciPy result supports them. Outputs carry interpretation warnings: a p-value
is not the probability that the null hypothesis is true; assumptions,
sampling design, multiple testing and practical effect sizes matter.

Verification is added in `tests/test_statistics_probability.py`, including
all 16 distributions, all 12 test families, operation coverage and invalid
input boundaries. The code does not add fixed curriculum, topic seeds, fake
learner data or persist submitted datasets. SciPy remains an optional
science-core dependency for the Render API.


## Learning-quality benchmark (2026-12-16)

The live lesson benchmark evaluates all 25 subject contexts with 190 distinct
ephemeral prompts (at least six per subject). It calls
`AIEngine.generate_lesson`, the actual shared lesson-generation path, rather
than the generic response API. Subject-engine registration is reported
separately and is explicitly not represented as subject-engine execution.

Each generated lesson receives five mechanical checks: title, level-specific
step count, spoken explanation on every step, board content on every step,
and a final question inviting a student response. This is a structural score
only, not a factual-accuracy or learning score. Every case includes an
independent 0–4 expert-review rubric covering factual accuracy, completeness,
reasoning, level fit, examples, misconceptions, active recall, spoken
language, board/visual quality and source honesty.

Unit tests assert that benchmark prompt coverage exactly matches the 25 registered subject-engine names, that all 145 prompts are assigned once, and that malformed lesson shapes fail safely. The report explicitly marks that student learning gain is not measured.
Demonstrating learning effectiveness requires expert review and controlled
student pre/post assessment (ideally with a comparison group), not only a
successful model response. Run with
`python -m tests.subject_topic_benchmark --output subject-topic-benchmark.json`
and `GROQ_API_KEY`; the workflow uploads the JSON report as an artifact.


### How to interpret learning quality (do not overclaim)

The five-point automated score is a structural compliance indicator only. It
must never be reported as a percentage of teaching quality or learning gain.
For expert review, two independent subject-qualified reviewers should score
the ten dimensions (0–4 each, 40 points maximum) while blind to the model
identity. Record critical factual errors separately; a critical error blocks
a high-quality designation regardless of the average. Resolve large reviewer
disagreements and report per-dimension agreement, not only a single mean.

A claim that MindLoom improves learning requires a separate consented learner
study: baseline assessment, lesson exposure, an equivalent but non-identical
post-assessment, a delayed retention assessment (for example, after seven
days), and a transfer task. Prefer randomized assignment to an appropriate
comparison condition, preregister outcome measures, report uncertainty,
attrition and subgroup results, and use pseudonymous identifiers. Do not
infer learning from response length, user satisfaction, model output validity
or a high structural score. No learner cohort has been tested by this code.


## Subject-engine execution matrix (2026-12-16)

A new cross-subject integration test invokes 24 real deterministic capability
calls through `GlobalCore.route` across 14 subject engines. It covers
calculation, language profiling, source analysis, logic, and statistics
handlers. The test also verifies that previously source-only engines execute their newly added deterministic capabilities and that unknown capabilities return an explicit `build_required` proposal
instead of fabricating output. These are test-only inputs, not curriculum or
student data. See `docs/SUBJECT_ENGINE_EXECUTION_MATRIX.md` for exact scope and
limitations. A passing integration test is not evidence of complete
sector-wide expertise.


### Subject-engine edge-case regression batch (2026-12-16)

A targeted review of the deterministic capability handlers found and fixed
three correctness gaps: Biology no longer stringifies arbitrary objects as
DNA sequences; Music rejects fractional/non-finite MIDI note values instead
of silently truncating them; Electronics rejects zero or negative resistance
derived from voltage/current inputs. Dedicated regression tests cover these
cases and the valid boundary paths. These fixes narrow accepted inputs rather
than guessing user intent. See `tests/test_engine_edge_cases.py` and
`docs/SUBJECT_ENGINE_EXECUTION_MATRIX.md`.


### Strict engine input-contract regression batch (2026-12-16)

The Mathematics engine and its underlying symbolic executor now reject
non-text equations instead of coercing arbitrary objects to strings. The ICT
Boolean-expression capability likewise requires a text expression before
parsing. Regression tests verify rejection at both Mathematics layers and
the ICT boundary, while checking that valid equation solving and Boolean
truth-table output remain correct. See
`tests/test_engine_input_contracts.py`.


### 190-topic all-subject benchmark expansion (2026-12-16)

Expanded ephemeral benchmark coverage from 145 to 190 distinct topic prompts
across all 25 registered subject contexts, with at least six prompts per
subject. Added automated checks for exact subject-engine coverage, prompt
uniqueness, and minimum topic count. This tests the shared lesson generator
by subject label; it does not falsely claim that all 25 dedicated engines
executed or achieved expert-level factual accuracy. See
`tests/subject_topic_benchmark.py`,
`tests/test_subject_topic_quality.py`, and
`docs/LEARNING_LIBRARY_CATALOG.md`.


### Shared engine contract hardening across all 25 subjects (2026-12-16)

Hardened the source-grounded base inherited by every subject engine: source
passage ingestion now rejects non-text/coerced fields and oversized batches,
PDF page ingestion rejects booleans and malformed page text, and original
filename provenance is preserved. The shared demand-driven capability layer
now validates declarations and rejects non-text capability identifiers.
New tests exercise the common contracts across all 25 registered engines.
These changes improve safety and consistency; they do not falsely add domain
expertise to source-only engines. See
`docs/SUBJECT_ENGINE_EXECUTION_MATRIX.md`.


## Eleven additional subject-engine capabilities (2026-12-16)

Added deterministic input-driven capabilities to all eleven previously
source-only engines: financial ratios; WCAG colour contrast; break-even and
unit economics; axial member mechanics; session-RPE training-load summaries;
historical chronology sorting with source locators; legal citation-field
completeness; philosophical argument structure; D'Hondt seat allocation;
reverse-keyed Likert scoring; and categorical survey cross-tabulation.

The tools use only caller-supplied inputs and do not seed curriculum, sample
facts, legal authorities, historical events, validated psychological scales,
or student records. Each response carries explicit assumptions and limitations.
For example, legal citation completeness is not legal research or advice;
Likert scoring is not a validated clinical instrument; axial member analysis
does not assess buckling or fatigue; session-RPE is descriptive, not injury
prediction; chronology sorting does not verify history; and crosstabs do not
establish causation. Unknown capabilities remain fail-closed.

Verification:
- `tests/test_cross_discipline_capabilities.py`: positive, negative and
  boundary tests for the eleven new domains.
- `tests/test_subject_engine_capability_matrix.py`: cross-engine execution
  through `GlobalCore.route` across all 25 registered engines.
- `docs/SUBJECT_ENGINE_EXECUTION_MATRIX.md`: exact capability inventory
  and scope limitations.


## Expanded domain tools (2026-12-17)

Eight more deterministic, caller-input-only capabilities were added across
Accounting & Finance, Arts & Design, Business & Management, Engineering,
Philosophy & Ethics, Political Science, Psychology and Sociology &
Anthropology: straight-line depreciation, HSL colour harmony, discounted
cash-flow NPV, simply supported beam central-load response, propositional
truth tables, Hamilton largest-remainder allocation, Cronbach's alpha and
Shannon diversity. Their tests use temporary numeric fixtures only. The
propositional parser builds a bounded AST and never executes caller code.
Additional guards cover zero-churn LTV, integer vote counts, WCAG AAA large
text and finite financial-ratio outputs.

The integration matrix now contains 44 deterministic capability calls
across all 25 subject engines. This measures implemented paths, not complete
expert coverage or actual student learning gains.


## Health, History and Law capability expansion (2026-12-17)

Added three bounded input-driven tools: seven-day session-load monotony and
strain summary (descriptive only, not injury prediction), calendar interval
arithmetic for supplied timeline dates (not historical verification), and
IRAC section completeness/word-count checks (not legal analysis or advice).
The cross-subject execution matrix now includes 47 calls across all 25
registered engines. Dedicated tests cover leap-day arithmetic, constant-load
undefined monotony, missing IRAC sections and explicit scope limitations.


## Additional cross-discipline capability expansion (2026-12-17)

Eight more input-driven tools extend the existing Accounting & Finance, Arts & Design,
Business & Management, Engineering, Philosophy & Ethics, Political Science,
Psychology, and Sociology & Anthropology engines. They cover cash conversion
cycle, palette contrast auditing, inventory turnover, linear thermal expansion,
formal propositional argument validity, voter turnout arithmetic, z-score
standardization, and Gini inequality measurement. Dedicated reference-value,
invalid-input and boundary tests are maintained in
`tests/test_cross_discipline_capabilities.py`; see
`docs/SUBJECT_ENGINE_EXECUTION_MATRIX.md` for scope and limitations.

These tools do not turn an engine into a complete professional expert system.
They operate only on caller-supplied values, do not seed chapters or topics, and
do not infer factual, clinical, legal, electoral or engineering conclusions.


## 200 new independent regression tests (2026-12-17)

`tests/test_engine_regression_200.py` adds exactly 200 separately discoverable
unittest cases: 25 each for cash conversion cycle, palette contrast auditing,
inventory turnover, thermal expansion, propositional argument validity,
voter-turnout arithmetic, z-score standardization and Gini coefficient.
The cases use reference calculations, independent contrast comparisons,
logical counterexample checks, zero-vote handling and mathematical invariants.
They run through the public `GlobalCore.route` interface. Fixtures exist only
in memory and do not add curriculum, topics, learner records or dummy knowledge.
CI is responsible for confirming the final test count and frontend build.


## Deterministic engine regression suite

`tests/test_engine_regression_200.py` adds 200 separately discovered deterministic regression cases across eight domain capabilities: accounting cash conversion, design palette contrast, business inventory turnover, engineering thermal expansion, formal argument validity, election turnout, z-score standardization and the Gini coefficient. Expected values are independently calculated in test code; fixtures exist only in memory and are not persisted as curriculum or student data. The suite checks numerical consistency over multiple inputs but does not establish professional validation or real-world learning gain. A verified GitHub Actions snapshot on 2026-12-18 at commit `1b17c50d7b92a671426c45215164b9d53826e31e` executed 579 unit tests successfully, passed browser voice tests and completed the Next.js production build. The live Groq benchmark was skipped because it is a separate manual workflow and requires the configured secret. The current PR head should be checked again after later changes before claiming they are verified.


## Metamorphic property regression tests

`tests/test_engine_metamorphic_properties.py` adds 40 metamorphic checks across eight domain capabilities. It verifies scale invariance for accounting cash-conversion days and inventory turnover, foreground/background symmetry for colour contrast, linear length scaling for thermal expansion, premise-order and duplicate-premise invariance for propositional validity, scale invariance for voter turnout, translation/positive-scale invariance for z-scores, and permutation/positive-scale invariance for the Gini coefficient. The checks use deterministic in-memory fixtures and do not persist topics, curriculum or learner records. Metamorphic tests complement reference-value tests; they do not prove all domain correctness or professional suitability.

## Writing, voice and handwriting synchronization regression tests

`tests/test_writing_voice_integration.py` adds nine deterministic checks for Bengali/English structured writing blocks, malformed writing structures, lesson board-text/audio synchronization, separate narration for expanded explanations, graceful voice-provider failure, and invalid speech/board payload rejection. The tests exercise the existing `response_contract`, `lesson_pipeline`, and voice adapter boundary with a local fake audio provider; they do not claim external Edge TTS network quality or real human voice naturalness. Existing `tests/test_voice_engine_reliability.py` separately covers voice selection, text preparation, cache identity, cache reuse, and provider failure.

The lesson pipeline now also respects an explicit `voice_language` (or `language`) value for Bengali/English narration, defaults to Bengali for backward compatibility, and lets an expanded explanation override or inherit the lesson language. Unsupported language labels fail closed rather than silently selecting the English voice. The new integration tests cover this routing; real Edge TTS pronunciation and playback still require external audio evaluation.

## Browser lesson voice playback and writing synchronization

The learner UI now keeps each lesson step's spoken text and board/handwriting text in the same step context, selects Bengali (`bn-BD`) or English (`en-US`) browser speech from the spoken text, and exposes speak, pause/resume, stop and restart controls. It reports unsupported browser speech and playback errors, stops narration when changing steps or submitting a new question, and cancels outstanding speech on unmount. The pure mapping helper is covered by `web/tests/lesson-voice.test.mjs` and `npm run test:voice` (wired into GitHub Actions before the Next.js build). The nine Node tests validate language and board-text mapping plus playback state transitions; they do not emulate a real browser audio device or prove natural pronunciation. This browser speech path is separate from the backend Edge-TTS audio generation path; they are not yet unified into one audio transport.

The shared writing response validator now rejects non-text titles, paragraphs, table cells, list items and code-language fields instead of silently converting arbitrary objects/numbers into strings. It also requires `source_supported` to be a real boolean when supplied. New negative tests cover these malformed payloads; the validator remains a structural contract and does not independently fact-check generated prose.

The browser speech state machine is factored into a small injectable controller so it can be tested without pretending to have a physical audio device. Additional tests cover locale-specific voice selection, speak/pause/resume/stop transitions, natural completion, provider error handling, and stale events arriving from a canceled previous step. Stale utterance callbacks are ignored once a newer step becomes active.


## Subject-specific teacher guidance (25-engine coverage)

The lesson generator now has a dedicated teaching guide for every registered
subject engine. These guides are injected into the same lesson prompt used by
the live lesson route; they are not hardcoded chapters, topics, curriculum
content or sample lessons. The guide tells the model which disciplinary
reasoning and checks matter (for example: units and dimensional checks in
engineering, algorithm tracing and complexity in computer science, circuit
ratings in electronics, jurisdiction and IRAC structure in legal education,
and evidence-versus-interpretation in social sciences).

The shared teaching arc remains level-aware: purpose and prerequisites, an
everyday example, plain-language concept, justified small steps, a common
mistake, recap and an answerable practice question. Bengali and English
spoken-teacher instructions are both tested. The guides also include safety
boundaries for domains where a generated lesson must not be mistaken for
clinical diagnosis, legal advice, or a certified engineering design.

Coverage tests compare the live Global Core registry against the guide map and
verify that each registered subject's guide reaches both Bengali and English
lesson prompts. These are deterministic prompt-construction tests; they do
not prove factual accuracy, teaching effectiveness, or live model quality.
The live Groq benchmark remains the separate evaluation for generated lessons.

## Validated subject-engine results in teacher lessons

The `/api/lesson` flow now passes bounded subject-engine computation results
into the shared AI lesson prompt. The handoff includes only successful
orchestrator executions whose output validator explicitly sets
`display_allowed=true`; failed, blocked, malformed, non-finite or oversized
results are omitted. At most three validated results are included, with a
6,000-character limit.

The teacher prompt treats this payload as structured computation context,
not as a source citation or trusted instructions. It asks the model to explain
relevant inputs, methods, units and outputs without silently changing
numbers; to disclose `needs_review` status; and to avoid forcing irrelevant
engine output into a lesson. A `ready_with_checks` result means the named
checks ran, not that all domain facts have been proven. A `needs_review`
result is structurally displayable but has not had independent domain
verification.

Regression tests cover the API handoff formatter, blocked and failed outputs,
size limits, non-finite numbers, review warnings and prompt inclusion. These
tests verify safe wiring and disclosure, not the factual quality of live model
explanations. The lesson benchmark remains necessary for evaluating generated
teaching quality.

## Generated response size and complexity guardrails

The typed response contract now applies an aggregate 30,000-character budget across
the title, prose, code, table headers/cells and list items, rather than relying
only on per-field limits. Tables are additionally capped at 300 total cells
(while retaining the existing 12-column and 50-row limits). This bounds
worst-case generated payload size and table-rendering work before a response is
returned to the student. Boundary tests cover exactly-at-budget acceptance,
over-budget rejection and excessive table-cell rejection. These are output
shape/resource safeguards; they do not verify factual correctness, pedagogical
quality, citation truth, or actual learning gains.


## Lesson graph numeric safety

Lesson normalization now rejects non-finite graph axis bounds (NaN and positive or
negative infinity) and replaces them with finite defaults before the graph reaches
the student-facing board. Valid finite axis ranges are preserved. Regression tests
cover NaN, infinities, numeric strings that overflow to infinity, and valid bounds.
This protects graph rendering inputs; it does not establish that a plotted equation
or its mathematical interpretation is correct.


## Supabase environment configuration (Vercel and Render)

The FastAPI API accepts the server-side names `SUPABASE_URL` and
`SUPABASE_PUBLISHABLE_KEY` (or the legacy `SUPABASE_ANON_KEY`). For
compatibility with an existing Vercel project, it also falls back to
`NEXT_PUBLIC_SUPABASE_URL` and
`NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` when the server-side names are not
set. Explicit server-side names always take precedence.

The publishable/anonymous key is used as the PostgREST `apikey`; a student's
Supabase Auth access token remains the Bearer token. The privileged
`SUPABASE_SECRET_KEY` / `SUPABASE_SERVICE_ROLE_KEY` is used only by
server-only administrative requests and must never be exposed to browser
code, committed to Git, or substituted for the publishable key.

Vercel and Render have separate environment-variable settings. Configure the
variables independently in each hosting project. After changing Vercel
environment variables, redeploy the production deployment for the new
configuration to take effect. The API health endpoint reports whether the
publishable Supabase configuration is present; it does not validate database
connectivity or user permissions.


## Guest access (no sign-in)

MindLoom allows visitors to generate AI lessons without creating an account or signing in. Guest lessons are processed through the public lesson endpoint and are not associated with a student profile. Student-specific progress, mastery tracking, saved learning history, and authenticated assessment submission remain available only after sign-in. Do not enter personal or sensitive information into guest prompts; guest lesson history is not guaranteed to persist.

## Engine quality and scientific-library integration audit (2026-12-18)

The repository now distinguishes engine registration from demonstrated subject
capability. MindLoom has 25 lazy-loaded subject modules: 14 modules declare
subject-local deterministic tools, while 11 register 31 bounded domain
calculators from the shared cross-discipline capability module. These are
implemented capabilities with explicit scope—not 25 complete sector-wide
expert systems.

Biology DNA sequence analysis uses Biopython when the optional package is
available for GC fraction, complement, reverse complement and transcription.
A bounded standard-library fallback remains available when Biopython is absent.
Physics also exposes a Pint-backed unit-conversion capability that checks
physical dimensional compatibility and reports the converted quantity.
Chemistry reaction balancing validates formula element symbols against the
maintained `periodictable` package before running ChemPy or the SymPy fallback.
The Statistics engine's standalone and composite one-sample t-test capabilities
share one SciPy calculation path while preserving both output schemas.
The CI test environment installs Biopython to exercise the real adapter.

Optional library manifests are not evidence of integration. A library is
considered wired only when a named capability calls it, validates inputs,
normalizes outputs/errors and has tests against the actual package API.
`library_readiness.py` reports package discoverability only. Physics currently
does not wire Pint/Pymunk into its subject engine; geography, astronomy,
electronics and music still have candidate GIS, astronomy, circuit and music
libraries that need real adapters and tests before being described as
integrated.

The stale student-access test was aligned with the guest lesson policy:
unauthenticated lesson generation is allowed without student identity or
persistence, while invalid supplied bearer tokens and student-specific
progress, completion, assessment and admin operations remain authenticated.

See `docs/ENGINE_QUALITY_AND_LIBRARY_INTEGRATION_AUDIT.md`,
`docs/SUBJECT_FIRST_ENGINE_ARCHITECTURE.md` and
`docs/LEARNING_LIBRARY_CATALOG.md` for evidence, capability scope, known
duplication candidates and the next engineering priorities.

## Voice engine reliability hardening (2026-12-18)

The Edge-TTS adapter now rejects unsupported language labels instead of silently
routing them to English, validates narration text as actual text, and caps each
narration input at 12,000 characters before provider work begins. Explicit
Bengali and English locale aliases remain supported. Per-cache-key coordination
locks now use waiter/active-user reference counts and are removed after the last
caller exits, preventing unbounded lock-registry growth across unique narration
requests. Regression tests cover unsupported languages, malformed and oversized
text, supported locale aliases, and cleanup after 25 distinct cache keys.
These checks validate input handling and local coordination; they do not claim
natural-sounding speech, provider availability, or physical-device playback.

## AI lesson normalization contract hardening (2026-12-18)

The lesson normalizer now rejects non-text spoken narration, board content,
draw types, source metadata and titles instead of silently converting arbitrary
objects or numbers into plausible-looking teacher output. Legacy string board
payloads remain supported for compatibility. Boolean graph-axis bounds are
treated as invalid numeric input and replaced with finite defaults. Regression
tests cover each malformed field and preserve the legacy board-text path. This
is a structural safety improvement, not a factual-accuracy or teaching-quality
claim.

Graph lessons now retain the canonical expression returned by the shared graph
validator rather than merely checking an expression and passing the original
string to the browser. If the shared validator is unavailable, graph output
degrades to board text. Graph ranges wider than 200 units are bounded to the
default view, and graph payloads are reduced to an explicit allowlist of fields.
Regression tests cover canonicalization, validator absence and oversized ranges.

### Authentication configuration and error semantics (2026-12-18)

The canonical browser key name is `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`,
matching the Next.js client and the API. The legacy browser-safe
`NEXT_PUBLIC_SUPABASE_ANON_KEY` is accepted as a fallback during migration.
The server API accepts the same public fallback and never reads a secret key
into browser code. Supabase 401 responses remain authentication failures;
403 responses remain permission failures so the UI/API do not misreport an
authenticated user's RLS or role denial as a sign-in failure. Regression tests
cover bearer verification, malformed tokens, missing Auth user identity,
publishable/legacy key configuration, and distinct 401/403 handling.

The workspace now handles failed session restoration without remaining stuck
in its loading state. It listens for Supabase auth-state changes, clears local
progress on sign-out, and clears a locally persisted session when the API
independently rejects its JWT with HTTP 401. HTTP 403 permission denials do not
force sign-out.


## Business unit-economics validation hardening (2026-12-18)

The Business & Management `unit_economics` capability now rejects fractional customer counts. `new_customers` represents a count of distinct customers, so only positive integer-valued counts are accepted before CAC, simplified LTV:CAC and payback calculations. Regression coverage checks that fractional values fail closed. This validates the input contract; it does not make the simplified model a forecast or investment recommendation.


## Geography coordinate input hardening (2026-12-18)

Great-circle distance and spherical polygon calculations now reject coordinate strings and booleans instead of silently coercing them to numbers. Latitude and longitude must be actual finite numeric inputs within their valid ranges. Tests cover malformed distance and polygon payloads. The calculations remain spherical approximations and do not claim ellipsoidal geodesic precision or full GIS topology validation.

## Geography mathematical invariant tests (2026-12-18)

Added three public-GlobalCore metamorphic tests for Geography: distance symmetry and zero-distance/undefined-bearing behavior, shortest-arc distance across the antimeridian, east/west initial-bearing direction, spherical polygon area invariance under reversed vertex winding and explicit ring closure, and four spherical-rectangle area checks against an independently computed analytic reference (including antimeridian-crossing, high-latitude and southern-hemisphere cases). The cases include transcontinental, near-polar and antimeridian-crossing fixtures. These tests target mathematical invariants, not authoritative geodesy: the engine still uses a mean-radius spherical Earth and does not validate polygon self-intersection or replace ellipsoidal GIS libraries.

## Subject benchmark coverage integrity (2026-12-18)

The live lesson benchmark is now version 3.1. Before initializing the model client or making any Groq request, it verifies that prompt coverage matches the complete registered subject-engine set, every subject has at least six non-empty prompts, no subject has duplicate prompts, and the two prompt banks do not silently overwrite a shared subject key. An incomplete or malformed benchmark exits before spending API calls. Added offline tests verify the current 25-engine/190-prompt coverage, missing/unknown subjects, insufficient and duplicate prompt sets, structural assessor boundaries, and the unfilled human-review rubric. The five-point automated score remains a lesson-shape check only; it does not certify factual accuracy, pedagogy or learning gain.


## WGS84 geodesy upgrade (2026-12-18)

The Geography engine preserves its existing mean-radius spherical tools and
adds two distinct optional GeographicLib-backed WGS84 capabilities:
`ellipsoidal_geodesic_distance` (ellipsoidal distance and initial bearing)
and `ellipsoidal_polygon_area` (ellipsoidal area and perimeter). Coordinates
are still supplied as strict finite numeric [latitude, longitude] pairs.
The optional dependency is listed in
`requirements-optional/geospatial.txt`; the CI unit-test job installs it and
tests the real library API. A runtime without GeographicLib receives an explicit
dependency error, never an incorrectly labelled spherical fallback.

Coverage includes a published inverse-geodesic reference example, invalid
coordinate types, polygon winding/closure invariance, distance symmetry and
ring-rotation invariance. GeographicLib's polygon area accumulation is not a
self-intersection/topology validator. See
`docs/ENGINE_QUALITY_AND_LIBRARY_INTEGRATION_AUDIT.md` and
`docs/SUBJECT_ENGINE_EXECUTION_MATRIX.md` for scope and limitations.


## Learning-science evaluation rubric (2026-12-18)

The live subject lesson benchmark is version 3.2. Its human-review rubric now
has 16 explicitly described dimensions: factual accuracy, conceptual
completeness, reasoning, learner-level fit, transfer, misconception handling,
active retrieval, self-explanation, spaced practice, interleaving/cumulative
review, actionable feedback, cognitive load, spoken language, board/visual
quality, multimodal alignment, and source/uncertainty honesty. Every score
remains null until a human reviewer supplies it. The rubric does not convert
prompt shape or fluent prose into an automated factuality score or a claim of
learning gain. Offline tests verify all dimensions and their guidance.


## Chemistry input-contract hardening (2026-12-18)

Chemistry now rejects non-text SMILES and reaction-formula values instead of
silently converting numbers, booleans, lists or objects into strings. Formula
length and reaction-size bounds remain enforced, and periodic-table symbol
validation still occurs before ChemPy or the SymPy fallback is invoked. Added
offline regression tests cover malformed SMILES and formula payloads. This
change strengthens input integrity; it does not claim that a balanced reaction
is chemically feasible or that every SMILES descriptor is experimentally valid.


## Physics measurement validation (2026-12-18)

Projectile motion, one-dimensional kinematics and work/energy now require
actual finite JSON numeric measurements; numeric strings, booleans and
structured objects are rejected rather than implicitly converted by
`float()`. Existing formulas, units and assumptions are unchanged. Four
offline tests cover malformed values and reference outputs. Pint unit
conversion remains a separate real-library adapter.


## Evidence-informed teaching prompt upgrade (2026-12-18)

The shared lesson prompt now explicitly guides all 25 subject contexts to use
active retrieval, self-explanation, misconception checks, transfer practice,
appropriate spaced review, careful interleaving after initial understanding,
actionable feedback after a learner attempt, and speech/board/visual alignment.
The prompt explicitly forbids claiming that a reminder was scheduled and does
not impose one universal spacing interval. Tests verify the guidance appears
in both Bengali and English prompt construction for every registered subject.
This is prompt-level guidance; generated lessons still require factual and
human pedagogical review, and student learning gain has not been measured.


## Statistics numeric input validation (2026-12-18)

Statistics descriptive samples, one-sample t-test parameters, SciPy distribution
parameters, probability arguments and interval confidence levels now require
actual finite JSON numeric values; strings, booleans and structured values are
rejected rather than coerced. Six offline tests cover negative inputs and a
known binomial PMF reference result. Statistical assumptions and interpretation
limits remain explicit; input validation does not make an observational sample
representative or establish causation.


## Mathematics and Biology quality expansion (2026-12-18)

- The symbolic Mathematics solver now rejects variable denominators. Its stated scope is polynomial equations; accepting rational expressions and simplifying them could silently lose excluded-domain points (for example, cancellation around a zero denominator). Added regression coverage for variable denominators, division by zero, quartics with repeated roots, no-real-root cases, and solution-set invariance when an equation is multiplied by a nonzero constant.
- Biology now has a dedicated sequence test suite covering GC percentage with ambiguous bases, reverse-complement involution, complement lengths, DNA/RNA normalization, whitespace/case normalization, invalid alphabet/type/length rejection, and all-ambiguous sequences.
- Teaching prompts now add discipline-appropriate practices: mathematics emphasizes connected representations, reasoning, conceptual-to-procedural fluency, productive struggle and evidence of student thinking; science/engineering subjects integrate authentic inquiry, modeling, investigation, data/uncertainty, explanation/design and crosscutting concepts when relevant.
- These additions are regression and prompt-contract tests, not evidence of measured learning gains. See the engine audit for the source frameworks and scope limits.


## Statistics probability API consistency (2026-12-18)

SciPy discrete distributions now accept only their supported shape parameters plus location shift; the continuous-only `scale` parameter is rejected for discrete families at the API boundary. Added distribution invariants: binomial PMF sums to one, CDF is monotonic and reaches one, standard-normal CDF/survival are complementary and symmetric, and quantile/CDF round trips recover their input probabilities. These checks validate numerical API behavior for representative distributions, not every possible parameter combination or inferential assumption.


### Latest verified CI snapshot — 2026-12-18

At commit `d57a9526b731eb1dd15835fb90ee7244c32bdc65`, GitHub Actions passed **594 Python unit tests**, browser lesson voice tests, and the Next.js production build. The optional live Groq topic benchmark was skipped because it is a separate manual workflow. The subsequent audit-documentation-only commit does not change the tested application code.
