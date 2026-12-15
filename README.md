# MindLoom User

Student-facing MindLoom learning application.

## Current application

- Python / Streamlit application.
- Uses server-side services for lesson generation, voice, and learning experiences.
- Keep provider credentials in the hosting environment; never commit secrets.

## Cloudflare security rollout

See [docs/CLOUDFLARE_SECURITY.md](docs/CLOUDFLARE_SECURITY.md) for the staged Cloudflare baseline covering HTTPS, WAF managed rules, API/login rate limits, Turnstile where applicable, origin protection, monitoring, and rollback.

**Deployment status:** the Cloudflare edge controls are not active merely because this document exists. The production hostname must be added to the Cloudflare account and traffic routed through its zone. Turnstile requires a registered hostname and server-side Siteverify validation. Do not put Turnstile secrets or provider keys in browser code.

## Local setup

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Configure required provider credentials only in local environment variables or the hosting platform's secret manager.
