"""Allow-listed Wikimedia retrieval with explicit freshness and provenance metadata."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen


_ALLOWED = {"en.wikipedia.org", "bn.wikipedia.org"}
_MAX_QUERY = 240
_MAX_EXTRACT = 7000
_TIMEOUT = 8
_USER_AGENT = "MindLoomEducationalResearch/1.0 (source attribution enabled)"


def _is_bengali(text: str) -> bool:
    return any("\u0980" <= char <= "\u09ff" for char in text)


class TrustedSourceRetriever:
    """Search and fetch Wikipedia summaries; never treat model memory as a citation."""

    def __init__(self, language: str | None = None, opener=None, clock=None):
        self.language = language
        self._opener = opener or urlopen
        self._clock = clock or time.time

    def _wiki_language(self, query: str) -> str:
        if self.language in {"en", "bn"}:
            return self.language
        return "bn" if _is_bengali(query) else "en"

    def _get_json(self, url: str) -> dict:
        request = Request(url, headers={"User-Agent": _USER_AGENT, "Accept": "application/json"})
        with self._opener(request, timeout=_TIMEOUT) as response:
            if getattr(response, "status", 200) != 200:
                raise ValueError("Source returned a non-success HTTP status.")
            raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("Source response exceeded the size limit.")
        return json.loads(raw.decode("utf-8"))

    def retrieve(self, question: str, limit: int = 3) -> dict:
        query = re.sub(r"\s+", " ", str(question or "")).strip()
        if len(query) < 3:
            return {"ok": True, "status": "query_too_short", "sources": []}
        query = query[:_MAX_QUERY]
        lang = self._wiki_language(query)
        host = f"{lang}.wikipedia.org"
        base = f"https://{host}/w/api.php"
        search_url = base + "?" + urlencode({
            "action": "query", "generator": "search", "gsrsearch": query,
            "gsrlimit": max(1, min(int(limit), 3)), "gsrnamespace": 0,
            "prop": "extracts|info|revisions", "exintro": 1, "explaintext": 1,
            "inprop": "url", "rvprop": "timestamp", "rvlimit": 1,
            "format": "json", "formatversion": 2,
        })
        try:
            payload = self._get_json(search_url)
            pages = payload.get("query", {}).get("pages", [])
            sources = []
            now = datetime.fromtimestamp(self._clock(), tz=timezone.utc)
            for page in pages[:3]:
                extract = re.sub(r"\s+", " ", str(page.get("extract") or "")).strip()
                if len(extract) < 100:
                    continue
                url = str(page.get("fullurl") or "")
                if not url.startswith(f"https://{host}/wiki/"):
                    continue
                revision = (page.get("revisions") or [{}])[0].get("timestamp")
                try:
                    revised = datetime.fromisoformat(revision.replace("Z", "+00:00"))
                    delta_days = (now - revised).total_seconds() / 86400
                    age_days = delta_days if delta_days >= 0 else None
                except (AttributeError, TypeError, ValueError):
                    revised, age_days = None, None
                excerpt = extract[:_MAX_EXTRACT]
                sources.append({
                    "title": str(page.get("title") or "Wikipedia article")[:240],
                    "url": url,
                    "domain": host,
                    "publisher": "Wikimedia Foundation / Wikipedia",
                    "license": "CC BY-SA; attribution required",
                    "retrieved_at": now.isoformat(),
                    "revision_timestamp": revised.isoformat() if revised else None,
                    "age_days": round(age_days, 1) if age_days is not None else None,
                    "freshness": "known" if age_days is not None else "unknown",
                    "content": excerpt,
                    "sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
                    "source_type": "allowlisted_live_web",
                })
            return {"ok": True, "status": "sources_found" if sources else "no_usable_sources", "sources": sources}
        except Exception as exc:
            return {
                "ok": False, "status": "source_unavailable", "sources": [],
                "error": f"Trusted-source retrieval failed: {type(exc).__name__}",
            }
