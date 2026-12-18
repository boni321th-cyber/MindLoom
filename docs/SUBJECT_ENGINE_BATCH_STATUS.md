# Engine and deployment status

## Production architecture

- Frontend: Next.js 15 / React 19 in `app/`.
- API: FastAPI in `api/index.py`, compatible with Vercel and a separate Render service.
- Subject architecture: 25 lazy-loaded subject engines in `src/engines/global_core.py`.
- Shared Global AI route: general and cross-domain science requests.
- Shared capabilities (diagram, voice, OCR, graphing, symbolic math, document ingestion and learning analytics) are reusable tools, not extra subject engines.

## Actual engine implementation status

The 25 registered modules are not 25 complete sector-wide expert systems.

- 14 engines contain subject-local deterministic capabilities (Mathematics, Physics, Chemistry, Biology, Geography, ICT, Economics, Statistics, Electronics, Astronomy, English, Bangla, Music and Computer Science).
- 11 further engines register 31 bounded domain-specific calculators from `cross_discipline_capabilities.py` (History, Business & Management, Accounting & Finance, Psychology, Sociology & Anthropology, Political Science, Philosophy & Ethics, Law, Engineering, Health & Sports Science and Arts & Design).
- Every engine inherits reviewed-source retrieval contracts. The inherited `domain_query` and `knowledge_search` names currently resolve to the same handler; they are aliases, not separate reasoning systems.
- Each deterministic capability has a limited mathematical or structural scope. Registration does not prove broad subject expertise, factual source coverage, or student learning gains.

See `docs/SUBJECT_FIRST_ENGINE_ARCHITECTURE.md` for the per-engine capability inventory and limitations.

## Library integration policy

The base `requirements.txt` remains intentionally small for the API deployment. Packages in `requirements-optional/` are optional worker dependencies and are not automatically installed by Render.

A library counts as integrated only when:
1. A named engine capability calls it lazily.
2. Inputs and resource bounds are validated before calling it.
3. Outputs and errors are normalized into the engine contract.
4. A test exercises the real package API, not only a mocked adapter.
5. Runtime location, native dependencies, model/data files and licensing are documented.

`library_readiness.py` reports package discoverability only. It must never be presented as proof of adapter integration. The Biology DNA sequence capability now uses Biopython when installed and retains a bounded standard-library fallback.

## Security and student data

- Supabase Row Level Security remains the row-ownership boundary.
- Student-specific progress, saved sessions and assessments require a verified Auth bearer token.
- Guest lesson generation is allowed without a session and does not persist student identity or history.
- A supplied but invalid bearer token must be rejected; it must not silently downgrade to guest mode.
- Admin authorization uses trusted server-managed `app_metadata.role`, never user-editable metadata.
- Service-role/secret keys stay on the server and are never exposed to browser code.

## Automated validation

The GitHub Actions workflow runs:
- Python unit tests, including optional SciPy and Biopython adapter coverage.
- Browser voice mapping tests.
- Next.js production build.
- The live Groq topic benchmark remains a manual workflow requiring `GROQ_API_KEY`; it evaluates the shared lesson generator, not direct engine expertise.

## Remaining work

1. Audit duplicated implementations and aliases before removing any public capability contract.
2. Expand the narrow capabilities in all 25 engines with independently checked reference cases and property tests.
3. Wire optional scientific libraries only where they add measurable domain value; do not install every heavy package in the public API process.
4. Add real adapter tests and worker/runtime compatibility checks for chemistry, physics, geography, astronomy, electronics, music and language tools.
5. Keep README and architecture inventories synchronized with executable code.
