"""Conservative claim-level evidence audit for generated educational answers.

This module never labels a natural-language claim as true. It reports whether
retrieved source text has lexical overlap, after source integrity checks.
"""
from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse

_ALLOWED_HOSTS = {"en.wikipedia.org", "bn.wikipedia.org"}
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?।])\s+")
_WORDS = re.compile(r"[\w\u0980-\u09ff]+", re.UNICODE)
_NUMBERS = re.compile(r"\d+(?:[.,]\d+)?", re.UNICODE)


def _tokens(value: str) -> set[str]:
    return {
        token.casefold() for token in _WORDS.findall(str(value or ""))
        if len(token) >= 3 and not token.isdigit()
    }


def _numbers(value: str) -> set[str]:
    return {item.replace(",", ".") for item in _NUMBERS.findall(str(value or ""))}


def extract_claims(response: dict, max_claims: int = 40) -> list[str]:
    """Collect sentence-sized candidate claims from prose/list/table blocks."""
    if not isinstance(response, dict):
        return []
    claims = []
    for block in response.get("blocks", []):
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        values = []
        if kind in {"paragraph", "warning"}:
            values = [block.get("content", "")]
        elif kind in {"bullet_list", "numbered_list"}:
            values = block.get("items", [])
        elif kind == "table":
            values = [cell for row in block.get("rows", []) if isinstance(row, list) for cell in row]
        for value in values:
            for sentence in _SENTENCE_SPLIT.split(str(value or "")):
                sentence = sentence.strip()
                if len(sentence) >= 20 and len(_tokens(sentence)) >= 3:
                    claims.append(sentence[:500])
                    if len(claims) >= max_claims:
                        return claims
    return claims


class ClaimEvidenceAuditor:
    """Audits source integrity and text overlap; not a semantic fact checker."""

    def audit(self, claims: list[str], sources: list[dict] | None) -> dict:
        usable = []
        rejected = 0
        for source in sources or []:
            if not isinstance(source, dict):
                rejected += 1
                continue
            parsed = urlparse(str(source.get("url") or ""))
            host_ok = parsed.scheme == "https" and parsed.hostname in _ALLOWED_HOSTS and not parsed.port
            content = str(source.get("content") or "")
            digest_ok = bool(content) and hashlib.sha256(content.encode("utf-8")).hexdigest() == source.get("sha256")
            if host_ok and digest_ok:
                usable.append(source)
            else:
                rejected += 1

        audited = []
        for claim in claims[:40]:
            claim_terms = _tokens(claim)
            claim_numbers = _numbers(claim)
            best = None
            for source in usable:
                source_terms = _tokens(source.get("content", ""))
                overlap = len(claim_terms & source_terms) / max(1, len(claim_terms))
                missing_numbers = sorted(claim_numbers - _numbers(source.get("content", "")))
                candidate = {
                    "title": str(source.get("title") or "Source")[:240],
                    "url": source.get("url"),
                    "term_overlap": round(overlap, 3),
                    "numeric_values_missing_from_source": missing_numbers,
                }
                if best is None or candidate["term_overlap"] > best["term_overlap"]:
                    best = candidate
            if best and best["term_overlap"] >= 0.65 and not best["numeric_values_missing_from_source"]:
                status = "text_overlap_candidate"
            elif best:
                status = "not_sufficiently_supported_by_retrieved_text"
            else:
                status = "no_integrity_checked_source"
            audited.append({"claim": claim, "status": status, "best_source": best})

        counts = {}
        for item in audited:
            counts[item["status"]] = counts.get(item["status"], 0) + 1
        return {
            "status": "audited" if audited else "no_claims",
            "claims": audited,
            "counts": counts,
            "integrity_checked_sources": len(usable),
            "rejected_sources": rejected,
            "independent_truth_verification": False,
            "warning": (
                "Text overlap is only a retrieval signal. It cannot establish entailment, correctness, "
                "context, causality or factual truth. Human or domain-specific verification is still required."
            ),
        }
