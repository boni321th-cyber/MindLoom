# Cloudflare security baseline for MindLoom-user

Status: **prepared, not yet enforced at the edge**.

This repository currently runs a Streamlit application (see `app.py`), not a Next.js/Vercel app. Do not deploy Next.js middleware or `next.config` security settings here. Configure Cloudflare in front of the actual public hostname only after its DNS is proxied through the correct Cloudflare zone.

## Required deployment sequence

1. Confirm the production hostname and add that domain to the Cloudflare account.
2. Verify DNS records and origin reachability before enabling proxying. Keep a documented rollback path.
3. Enable HTTPS with Full (strict) only after the origin has a valid certificate; enable Always Use HTTPS and TLS 1.2+.
4. Enable Cloudflare's available Free Managed Ruleset first. Review Security Events for false positives before tightening rules. Do not enable Under Attack Mode as a permanent default.
5. Add rate limits only after confirming real request paths. Suggested starting points for review (not auto-applied): login/auth endpoints 5-10 failed attempts per minute per IP; general API paths 60-120 requests/minute per IP. Tune to real usage and plan limits.
6. If a custom authentication/form endpoint is added, integrate Turnstile using a server-side Siteverify call. Never trust a client-side token alone. Store the Turnstile secret only in the server environment; never commit it or expose it to Streamlit/browser code.
7. Restrict origin access to Cloudflare where the hosting provider supports stable origin allowlisting. Do not block direct origin access until health checks and rollback have been tested.

## Application safeguards

- Keep provider/API secrets in Render environment variables or the hosting secret store.
- Never log passwords, access tokens, API keys, full prompts, or student answer content.
- Keep per-user authorization and rate limits server-side; edge IP limits are only an additional layer.
- Validate all user-controlled inputs and cap upload/body sizes.
- Use secure, HttpOnly, SameSite cookies for any custom auth session. Do not invent a custom session scheme around Streamlit.
- Keep Streamlit and Python dependencies patched; run tests and dependency checks before deployment.
- Avoid collecting student IP addresses or unnecessary personal data in analytics.

## Cloudflare configuration checklist

- [ ] Domain/zone verified and DNS proxy status reviewed
- [ ] Origin TLS certificate verified; Full (strict) enabled
- [ ] Always Use HTTPS enabled
- [ ] Free Managed Ruleset enabled and monitored
- [ ] Login/API rate limits configured against verified paths
- [ ] Turnstile server-side verification added where applicable
- [ ] Origin bypass risk assessed
- [ ] Security Events reviewed after rollout
- [ ] Rollback steps documented and tested

## Important limitations

Cloudflare WAF, zone rate-limiting rules, and origin restrictions cannot protect a hostname until the domain is on the account and traffic is routed through Cloudflare. Turnstile can be used independently, but requires a registered widget hostname and server-side verification. This document does not claim that any edge policy has been activated.

References:
- https://developers.cloudflare.com/waf/
- https://developers.cloudflare.com/waf/managed-rules/
- https://developers.cloudflare.com/waf/rate-limiting-rules/
- https://developers.cloudflare.com/turnstile/
