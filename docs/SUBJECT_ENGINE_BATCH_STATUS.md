# Engine and deployment status

## Production engine policy

- Dedicated subject engines: Mathematics, Physics, Chemistry only.
- Every other domain uses one shared Global AI Engine.
- Subject selectors change context and reusable library selection; they do not
  create additional engines.
- Shared deterministic capabilities remain reusable and subject-neutral.

## Current implementation

- Next.js 15 / React 19 frontend in `app/`.
- FastAPI serverless entry point in `api/index.py`.
- Vercel routes `/api/*` to FastAPI.
- Global Core lazily instantiates only Mathematics, Physics and Chemistry.
- Global AI lesson generation serves all subjects.
- Supabase project contains student profiles, learning sessions, assessment
  attempts, skill mastery, error patterns, recommendations, activity events,
  platform settings and admin audit tables. RLS is enabled on these tables.

## Automated validation

The GitHub Actions workflow runs:
- Python standard-library unit tests.
- Next.js production build.

The live topic benchmark is manual and requires `GROQ_API_KEY`; it must not be
reported as passed until the workflow completes and its artifact is reviewed.

## Remaining integration work

- Connect Supabase Auth to the frontend and pass user-scoped access tokens.
- Add authenticated student write policies and wire session/assessment
  persistence through the API.
- Complete the student dashboard, roadmap, mastery and weakness workflows.
- Complete the admin panel with server-verified admin roles and immutable audit
  events; never grant admin access based on user-editable metadata.
- Add Cloudflare edge protections only after confirming the account's zone,
  domain and active project bindings.
- Verify the production Vercel deployment and runtime environment variables.
