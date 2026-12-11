"""Deterministic checks for source integrity, provenance and limited evidence overlap."""
from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse


_ALLOWED_HOSTS = {"en.wikipedia.org", "bn.wikipedia.org"}


def _terms(text: str) -> set[str]:
    return {
        token.lower() for token in re.findall(r"[\w\u0980-\u09ff]{3,}", str(text or ""))
        if not token.isdigit()
    }


class EvidenceVerifier:
    """Checks source metadata and lexical support; does not prove a claim is true."""

    def verify(self, sources: list, claims: list | None = None, max_age_days: int = 365) -> dict:
        claims = claims or []
        results = []
        for source in sources or []:
            parsed = urlparse(str(source.get("url") or ""))
            host_ok = parsed.scheme == "https" and parsed.hostname in _ALLOWED_HOSTS
            content = str(source.get("content") or "")
            digest_ok = bool(content) and hashlib.sha256(content.encode("utf-8")).hexdigest() == source.get("sha256")
            age = source.get("age_days")
            fresh = isinstance(age, (int, float)) and 0 <= age <= max_age_days
            source_claims = []
            source_terms = _terms(content)
            for claim in claims:
                claim_terms = _terms(claim)
                overlap = len(claim_terms & source_terms) / max(1, len(claim_terms))
                source_claims.append({
                    "claim": str(claim)[:500],
                    "term_overlap": round(overlap, 3),
                    "lexically_supported": overlap >= 0.5,
                })
            integrity = host_ok and digest_ok
            results.append({
                "title": source.get("title"),
                "url": source.get("url"),
                "host_allowed": host_ok,
                "content_hash_valid": digest_ok,
                "freshness": "fresh" if fresh else ("stale" if isinstance(age, (int, float)) else "unknown"),
                "integrity_passed": integrity,
                "claim_checks": source_claims,
                "verification_scope": "URL allow-list, content hash, revision age and lexical overlap only; not independent proof of factual truth.",
            })
        return {
            "ok": bool(results) and all(item["integrity_passed"] for item in results),
            "status": "integrity_checked" if results else "no_sources_to_verify",
            "results": results,
            "warning": "Lexical overlap and source integrity do not establish that a factual claim is true.",
        }
