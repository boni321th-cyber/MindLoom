# Production readiness and launch checklist

This document is the operational gate for the first real MindLoom production release. A green build is necessary, but it is not proof that the hosted service is configured or reachable.

## Deployment topology

- **Web:** Next.js application, intended for Vercel.
- **API:** FastAPI application, intended for the Render web service defined in `render.yaml`.
- **Database/Auth:** Supabase.
- **AI provider:** Groq.
- **API routing:** The browser uses same-origin `/api/*` when `NEXT_PUBLIC_API_BASE_URL` is empty. When using the separate Render API, set that variable to the Render service's HTTPS origin so browser calls go directly to Render.

Do not deploy the same API path through two different origins unintentionally. Pick one API routing mode and verify it end-to-end.

## Required environment configuration

| Host | Variable | Required | Purpose |
| --- | --- | --- | --- |
| Vercel (build/runtime) | `GROQ_API_KEY` | If Vercel hosts API | AI lesson generation |
| Vercel (build) | `NEXT_PUBLIC_API_BASE_URL` | When using Render API | Render API origin; omit for same-origin Vercel API |
| Vercel (build) | `NEXT_PUBLIC_SUPABASE_URL` | Yes for browser auth | Public Supabase project URL |
| Vercel (build) | `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` or the supported `NEXT_SUPABASE_PUBLISHABLE_KEY` alias | Yes for browser auth | Browser-safe Supabase publishable key |
| Render | `GROQ_API_KEY` | Yes | AI lesson generation |
| Render | `SUPABASE_URL` | Yes for student data | Supabase project URL |
| Render | `SUPABASE_PUBLISHABLE_KEY` | Yes for student data | Browser-safe Supabase publishable key for server-side API-key header |
| Render | `MINDLOOM_ALLOWED_ORIGINS` | Yes when API is cross-origin | Exact comma-separated Vercel production origin(s), no wildcard |
| Render | `SUPABASE_SERVICE_ROLE_KEY` or `SUPABASE_SECRET_KEY` | Admin features only | Server-only privileged queries; never expose to browser |

Never place a Supabase service-role/secret key in a `NEXT_PUBLIC_*` variable, frontend bundle, repository file, or client request.

## Launch sequence

1. **Source gate:** review the complete release diff and require the current PR's unit tests and web build to pass. Do not merge a failing or still-running CI revision.
2. **Release gate:** merge the reviewed release branch into `main` only after explicit release approval. Confirm the production branch SHA.
3. **Vercel gate:** link the repository with `main` as production branch, configure the required browser-safe Supabase values and selected API routing mode, then wait for a READY production deployment.
4. **Render gate:** deploy the Blueprint service, set all required secrets in the Render dashboard, set the exact Vercel origin in CORS, and verify the service's health endpoint.
5. **Supabase gate:** verify Auth email confirmation and production redirect URLs; confirm all required migrations are applied; verify RLS and admin role setup without exposing service credentials.
6. **Live smoke gate:** verify `/api/health`, guest lesson generation, browser sign-up/sign-in, a protected progress request, lesson persistence, completion, assessment generation/submission, and sign-out. Test from a real browser against the production domains.
7. **Operations gate:** verify logs, error reporting, backups/restore path, rate limits, provider quotas, and hosting capacity before inviting students.

## Current verified blockers (2026-12-18)

- The connected Vercel team has no project linked to `boni321th-cyber/MindLoom-user`; its only visible linked project belongs to a different repository. No MindLoom production Vercel deployment has been verified.
- The repository's Render Blueprint currently declares `plan: free`. This is a development/initial validation setting, not evidence of production capacity or an agreed paid hosting tier.
- Render's `GROQ_API_KEY`, Supabase publishable key, service-role key, and allowed-origin values are dashboard secrets/settings and cannot be inferred from the repository. They must be configured by the account owner.
- The latest release candidate must pass its current CI run after the last source change. A previous CI revision failed an existing Economics regression assertion; that experimental behavior was reverted without modifying or adding tests.
- The release branch is ahead of `main`; the production branch has not yet received these audited changes. Do not describe the audited branch as live production.

## Scope and honesty

- Package inventory is not proof that a scientific library is installed in the hosted runtime or used by a production adapter.
- CI success is not a live smoke test.
- A health response that reports configured flags is not proof that Supabase Auth, database RLS, or Groq generation work with real production credentials.
- Do not publish a production-ready claim until all launch gates above have evidence.
