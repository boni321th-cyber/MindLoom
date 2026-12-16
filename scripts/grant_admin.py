"""Grant the initial MindLoom administrator role using a server-side Supabase key.

Usage:
  SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... python scripts/grant_admin.py admin@example.com

This is an operator-only script. Never deploy it as a public endpoint.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def request(url: str, key: str, method: str = "GET", body: dict | None = None):
    headers = {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode())


def main() -> int:
    if len(sys.argv) != 2 or "@" not in sys.argv[1]:
        print("Usage: python scripts/grant_admin.py <account-email>", file=sys.stderr)
        return 2
    base = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SECRET_KEY", "")
    if not base or not key:
        print("SUPABASE_URL and a server-side Supabase secret are required.", file=sys.stderr)
        return 2
    email = sys.argv[1].strip().casefold()
    page = 1
    user = None
    while page <= 100:
        result = request(f"{base}/auth/v1/admin/users?page={page}&per_page=100", key)
        users = result.get("users", []) if isinstance(result, dict) else []
        user = next((u for u in users if str(u.get("email", "")).casefold() == email), None)
        if user or len(users) < 100:
            break
        page += 1
    if not user:
        print("No Auth account matches that exact email. No changes made.", file=sys.stderr)
        return 1
    metadata = dict(user.get("app_metadata") or {})
    metadata["role"] = "admin"
    updated = request(f"{base}/auth/v1/admin/users/{urllib.parse.quote(user['id'], safe='')}",
                      key, method="PUT", body={"app_metadata": metadata})
    if updated.get("id") != user.get("id") or (updated.get("app_metadata") or {}).get("role") != "admin":
        print("Supabase did not confirm the administrator role update.", file=sys.stderr)
        return 1
    print("Administrator role granted. Sign out and sign in again to refresh the token.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
