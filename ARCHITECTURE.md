# MindLoom Architecture

MindLoom remains a Streamlit application. This document defines boundaries before moving existing modules.

## Layers
- src/core/: shared contracts, errors and domain-neutral helpers. No Streamlit/provider imports.
- src/config/: environment-backed settings. Never commit secrets.
- src/backend/services/: application use-cases (lesson orchestration, cache, AI, queue, rate limiting).
- src/frontend/: Streamlit presentation and reusable UI. Existing src/ui/ remains the compatibility layer during migration.
- src/data/: schemas and persistence adapters; user content and generated cache remain outside source control.
- src/engines/: subject engines. Engines return lesson data and should not render Streamlit UI.
- tests/: fast unit and import tests; optional integration tests are marked separately.

## Runtime flow
Streamlit UI -> application service -> subject engine / AI provider -> cache -> validated lesson payload -> lesson player.

## Migration rules
1. Preserve existing public imports until callers are migrated.
2. Keep heavyweight/native packages optional and import them lazily.
3. Never silently substitute an unrelated lesson when an engine cannot handle a topic.
4. Do not commit .env, cache, generated audio, databases, or local audit artifacts.
5. Run compile/import/unit checks before merging this branch.
