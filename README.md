# MindLoom

MindLoom is a modular AI learning workspace built around one unified engine per knowledge domain. Its architecture is intended to grow across broad subject areas rather than being restricted to a fixed list of lessons, chapters, or sample topics.

## Core principles

- **No seeded curriculum:** production code must not ship hardcoded demo chapters, example topics, or fabricated subject knowledge.
- **Broad domain coverage:** each subject is represented by one unified engine. Internal capabilities are implementation units, not separate subject products.
- **Demand-driven capability growth:** a missing capability is reported as a build proposal requiring specification, trusted evidence, acceptance tests, security review, and human approval. It is never auto-generated and executed.
- **Evidence-gated knowledge:** imported passages remain pending until an attributable review decision. A source's existence or integrity does not prove that its claims are true.
- **Fail safely:** malformed inputs, broken adapters, and engine exceptions should produce bounded structured errors rather than crash unrelated requests.
- **Temporary test prompts only:** test questions may be generated during evaluation, but must not be persisted as product knowledge.

## Architecture

- `src/engines/global_core.py` — lazy, thread-safe routing across the eight subject engines.
- `src/engines/demand_driven_subject_engine.py` — capability registry, lazy loading, validation, and approval-required build proposals.
- `src/engines/source_grounded_subject_engine.py` — source passage ingestion, review lifecycle, retrieval, and citation metadata.
- `src/engines/response_contract.py` — bounded typed response validation.
- `src/engines/question_router.py` — multilingual question normalization and bounded routing payload validation.
- `src/engines/voice_engine.py` — multilingual text-to-speech preparation, language selection, caching, and concurrent request handling.
- Subject engines: Biology, Geography, Chemistry, Physics, Mathematics, ICT, Statistics, and Economics.

Each subject engine combines its domain-wide evidence retrieval interface with reusable computational capabilities where implemented. The capability manifest is the authoritative list of currently executable operations; it should not be mistaken for complete coverage of the entire academic discipline.

## Current subject engine capabilities

The following are implementation capabilities, not a fixed curriculum or a limit on future domain coverage:

| Subject | Current executable examples |
|---|---|
| Biology | DNA sequence analysis |
| Geography | Great-circle distance and spherical polygon area |
| Chemistry | Formula parsing and optional chemistry-library adapters |
| Physics | Projectile motion, linear kinematics, work and energy |
| Mathematics | Bounded symbolic polynomial equation solving |
| ICT | Number-base conversion, logic truth tables, Boolean expressions |
| Statistics | Descriptive statistics, frequency tables, Pearson correlation |
| Economics | Linear market equilibrium and midpoint price elasticity |

All eight engines expose evidence retrieval for their domain. Retrieval only returns reviewed material; no evidence match means the engine must not invent a source-backed factual answer.

## Verification

Run the automated suite from the repository root:

```powershell
python -m unittest discover -s tests -v
```

The optional live topic benchmark is a separate manual GitHub Actions workflow and requires `GROQ_API_KEY`. A skipped benchmark is not a passing live benchmark. Automated tests establish software behaviour, not factual accuracy across every domain; subject-matter review and broader live evaluation remain necessary.

## Development log

### 2026-12-16 — Demand-driven Biology, Physics, and Geography library adapters

- Biology DNA sequence analysis now attempts Biopython's sequence implementation only when that capability executes; the validated standard-library path remains the fallback.
- Physics now exposes a general Pint-backed unit conversion capability. It validates finite numeric measurements and bounded unit strings, reports dimensionality, and returns an explicit optional-dependency error rather than silently guessing conversions when Pint is unavailable.
- Geography now exposes WGS84 ellipsoidal geodesic distance through PyProj, alongside the existing spherical great-circle calculation. Missing PyProj is reported explicitly; the spherical capability remains available as a separately named model.
- The library registry now lists these three adapters only because their matching capabilities are actually wired. No optional package is imported at engine startup and no package is auto-installed.
- Added mocked adapter tests for successful selection, missing-library behaviour, correct API calls, and registry declarations. These tests prove routing/fallback contracts, not that every deployment has these optional packages installed.
- Optional packages are intentionally not added to the mandatory requirements list; install Biopython, Pint, or PyProj only in environments that need those capabilities.
- GitHub Actions verification for this batch is pending.

### 2026-12-16 — Lazy scientific-library routing and diagnostics

- Added an explicit per-subject library registry. It reports only adapters wired into current capabilities; it does not claim every installed package is integrated.
- Added `library_status()` to all eight subject engines. Availability/version checks do not import optional packages at engine startup and never install dependencies.
- Routed Chemistry's RDKit, ChemPy, and Cantera adapters through a common lazy-import helper. ChemPy retains its SymPy stoichiometric fallback.
- Extended Statistics Pearson correlation with an optional SciPy significance test. The deterministic coefficient remains available when SciPy is missing or fails.
- Added tests for all eight engine diagnostics, lazy imports, unknown subjects, and SciPy success/fallback.
- Current integration gap: Biology, Geography, Physics, ICT, and Economics have no third-party library adapters wired yet. Pint, Pymunk, NumPy, and Pandas may be installed but are not currently used by those engines. This distinction is intentional and visible in diagnostics.
- CI verification for this batch is pending.

### 2026-12-16 — Cross-engine provenance and shared retrieval resilience

- Preserved the uploaded document filename in each source-grounded passage so downstream citations can identify the original file.
- Tightened document-ingestion provenance types: title and digest must be strings; optional subject and filename metadata must also be correctly typed and bounded.
- Isolated malformed shared-RAG responses. Non-object responses, malformed match lists, incomplete records, and non-approved shared matches are ignored instead of breaking valid locally reviewed retrieval.
- Added cross-subject contract tests for all eight engines, including empty knowledge state, pending-review isolation, approval-gated retrieval, source filename citation, malformed document metadata, and malformed shared-store responses.
- Automated verification for this batch is pending until the GitHub Actions run completes.

### 2026-12-16 — Global Core reliability and project documentation

- Added this README to document architecture, operating constraints, current capabilities, and ongoing verification status.
- Hardened Global Core so an engine whose `version` property raises an exception cannot turn an otherwise successful engine execution into a failed request. Metadata now falls back to `unknown`.
- Added a regression test for broken engine version metadata.
- Existing verification baseline before this change: 240 automated tests passed in GitHub Actions. The live 80-prompt topic benchmark was skipped; it has not been counted as completed.
- The new regression test still requires a fresh CI run before its result can be reported as verified.

### 2026-12-16 — Strict source-review identity and provenance validation

- Changed passage review to require a string passage ID, reviewer identity, and rationale; arbitrary objects are no longer silently converted into audit metadata.
- Optional source provenance fields must now be strings within the documented length bound. Malformed provenance rejects that passage rather than being stringified into citation metadata.
- Added regression tests for invalid reviewer/rationale types, invalid passage ID types, and malformed optional provenance.
- Automated verification is pending for this change; see the linked GitHub Actions run before treating the tests as passing.

### Earlier completed reliability work

- Voice Engine: request-local error isolation, per-key concurrency locking, bounded lock lifecycle, Bengali/English voice selection, and language-aware speech text preparation.
- Question routing: Unicode-safe multilingual normalization, bounded model fields and payloads, finite-number checks, and safer handling of malformed model JSON.
- Global Core: lazy loading of all eight subject engines, synchronized instance creation, structured failure isolation, and router-owned identity fields.
- Response contract: bounded block counts, text size, table dimensions, and strict source-support typing.
- Source-grounded ingestion: bounded batches and passage sizes, attributable review decisions, and approved-only retrieval.
- Teaching prompts: separate direct-answer and teaching behaviours, with natural Bengali and English narration requirements.

## Development rules

1. Inspect the current implementation before changing it.
2. Do not add hardcoded subject topics, chapters, sample facts, or fake knowledge to production.
3. Use transient prompts and synthetic input values only inside tests.
4. Work across all relevant subject engines where a shared architectural change applies.
5. Add regression tests for every reliability or correctness fix.
6. Record each meaningful change and its actual verification result in this README.
7. Do not describe a test as passing until the relevant CI or local test output confirms it.
