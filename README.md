# MindLoom User

MindLoom User is deployed as a Next.js frontend with a FastAPI serverless API.

## Application architecture

- **Frontend:** Next.js 15 / React 19, rooted at `app/`.
- **Backend:** FastAPI entry point at `api/index.py`.
- **API routing:** Vercel rewrites `/api/*` to the FastAPI function.
- **Legacy interface:** The previous Streamlit entry point is retained as `streamlit_app.py` for optional separate hosting. It is not the Vercel frontend.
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

The root `app.py` entry point has been removed from the deployment tree to prevent Vercel from mis-detecting the legacy Streamlit application as a Python Function.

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

## Optional legacy Streamlit run

The legacy interface can be hosted separately if needed:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true
```

Do not use the Streamlit start command for the Vercel Next.js deployment.

## Migration safety

Before replacing the old `main` branch, its previous head was preserved in:

`backup/main-before-nextjs-replacement-2026-12-16`

This backup is retained for recovery and historical reference.


## Engine architecture policy

MindLoom uses exactly three dedicated subject engines: Mathematics, Physics,
and Chemistry. Every other subject is handled by one shared Global AI Engine.
Subject selectors choose context and reusable libraries; they do not create
additional subject engines. Shared calculators, graphing, diagrams, OCR and
document tools are reusable capabilities, not subject engines.

## Student data and security

Student data is stored in Supabase with Row Level Security. Use only publishable
keys in browser code; service-role/secret keys must remain server-side. Admin
authorization must use trusted server-side roles, never user-editable metadata.


## Benchmarking

The manual live benchmark covers 100 complex prompts across ten subject contexts (10 per context). It requires the GitHub Actions secret GROQ_API_KEY. A valid structured response is not equivalent to verified factual accuracy; the generated report explicitly requires human subject review.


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
