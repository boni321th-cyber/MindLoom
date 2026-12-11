"""Atomic shared state adapter for Upstash Redis REST (serverless-safe)."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SharedStoreError(RuntimeError):
    """Shared state is configured but could not be reached."""


class UpstashRedisStore:
    def __init__(self, url, token, timeout=2.5):
        self.url = url.rstrip("/")
        self.token = token
        self.timeout = float(timeout)

    def eval(self, script, keys=(), args=()):
        body = json.dumps(["EVAL", script, len(keys), *keys, *[str(v) for v in args]]).encode()
        request = Request(
            self.url, data=body, method="POST",
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if "error" in payload:
                raise SharedStoreError("Shared state command failed")
            return payload.get("result")
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            raise SharedStoreError("Shared state service unavailable") from exc
