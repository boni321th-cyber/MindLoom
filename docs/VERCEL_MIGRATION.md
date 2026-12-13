# MindLoom Vercel-native migration

## Target deployment shape

- The current Streamlit app remains in app.py during the migration; it is not a Vercel API entrypoint.
- api/index.py exports the FastAPI app for Vercel Python Functions.
- web/ is a Next.js frontend intended for a separate Vercel project with Root Directory set to web.
- The API project uses the repository root and an explicit Vercel entrypoint so the legacy Streamlit app.py is not selected accidentally. The Vercel runtime requirements are kept lean in requirements.txt; legacy Streamlit-only packages remain in requirements-streamlit.txt.
- Existing Python subject engines remain the backend domain layer.

## Migration slices

1. API health, question routing, task planning, engine execution and lesson generation.
2. Port the complete question builder and response renderers, including tables, maths, graphs and diagrams.
3. Port the interactive lesson player and voice synchronization.
4. Replace local-only uploads, cache and knowledge storage with persistent services suitable for serverless instances.
5. Add shared rate limits, daily budget enforcement, auth, security controls and observability.
6. Add API and frontend integration tests, deploy Preview, test all primary user journeys, then promote to Production.

## Environment configuration

API project:
- GROQ_API_KEY
- MINDLOOM_ALLOWED_ORIGINS (the deployed frontend origin)

Web project:
- NEXT_PUBLIC_MINDLOOM_API_URL (the deployed API origin)

Never commit secrets. The starter frontend uses browser speech synthesis as a temporary voice fallback; it is not a replacement for the existing Edge-TTS voice engine.

## Current scope

The initial Next.js page supports question submission and sequential playback of the lesson steps returned by the API. The root requirements file is deliberately trimmed for the 500 MB Vercel Function bundle limit; install requirements-streamlit.txt only when running the legacy Streamlit UI locally. It is a migration foundation, not yet feature parity with the existing Streamlit product. Knowledge upload/review, persistent RAG, citations, evidence audit, diagrams/graphs, handwriting sync, audio caching and multi-user budgets remain to be ported and verified before the old UI can be retired.
