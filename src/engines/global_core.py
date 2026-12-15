"""Compatibility facade over the one shared capability registry.

Subject is contextual metadata only. This module does not construct, cache, or
dispatch to per-subject engine objects.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from src.engines.global_capabilities import execute_global_capability

_SUPPORTED_SUBJECTS = (
    "astronomy", "bangla", "biology", "chemistry", "economics", "electronics",
    "english", "geography", "ict", "mathematics", "multilingual", "music",
    "physics", "statistics",
)
_ALIASES = {
    "math": "mathematics", "geo": "geography",
    "computer science": "ict", "computer/ict": "ict",
    "bengali": "bangla", "song": "music", "electronic": "electronics",
}
_SUBJECT_CAPABILITIES = {
    ("bangla", "text_analysis"): "bangla_text_analysis",
    ("english", "text_analysis"): "english_text_analysis",
    ("multilingual", "text_profile"): "multilingual_text_profile",
    ("music", "chord_analysis"): "music_chord_analysis",
}


class GlobalCore:
    """Legacy API facade; all executable operations use shared capabilities."""

    @property
    def subjects(self) -> tuple[str, ...]:
        """Supported subject labels, not a registry of subject-engine instances."""
        return _SUPPORTED_SUBJECTS

    def route(self, subject: str, capability: str,
              payload: dict[str, Any]) -> dict[str, Any]:
        key = str(subject or "").strip().lower()
        key = _ALIASES.get(key, key)
        if key not in _SUPPORTED_SUBJECTS:
            return {"ok": False, "status": "unknown_subject",
                    "supported_subjects": list(self.subjects)}
        if not isinstance(payload, dict):
            return {"ok": False, "status": "invalid_input",
                    "error": "Capability input must be an object."}

        operation = _SUBJECT_CAPABILITIES.get((key, str(capability or "").strip().lower()),
                                               str(capability or "").strip().lower())
        if operation in {"domain_query", "knowledge_search"}:
            query = payload.get("query")
            if not isinstance(query, str) or not query.strip():
                return {"ok": False, "status": "invalid_input",
                        "error": "query_must_be_nonempty_text"}
            try:
                from src.engines.rag_knowledge_base import RAGKnowledgeBase
                evidence = RAGKnowledgeBase().retrieve(query.strip(), subject=key, limit=20)
            except Exception as exc:
                return {"ok": False, "status": "knowledge_store_unavailable",
                        "error": type(exc).__name__}
            citations = []
            for match in evidence.get("matches", []):
                source = match.get("source") or {}
                review = match.get("review") or {}
                citations.append({
                    "passage_id": match.get("chunk_id"),
                    "title": source.get("title"),
                    "filename": source.get("filename"),
                    "locator": source.get("locator"),
                    "document_sha256": source.get("document_sha256"),
                    "reviewer": review.get("reviewer"),
                    "reviewed_at": review.get("reviewed_at"),
                })
            evidence["citations"] = citations
            return {"ok": bool(evidence.get("ok")),
                    "status": evidence.get("status", "knowledge_search_completed"),
                    "subject": key, "capability": operation, "result": evidence}

        executed = execute_global_capability(operation, payload)
        result = executed.get("adapter_result")
        if result is None:
            result = {"ok": executed.get("ok", False),
                      "status": executed.get("status"),
                      "error": executed.get("error")}
        return {
            "ok": bool(executed.get("ok")),
            "status": executed.get("status", "execution_failed"),
            "subject": key,
            "capability": operation,
            "result": result,
        }

    def health(self) -> dict[str, Any]:
        return {
            "status": "ready",
            "architecture": "single_global_engine_shared_capability_registry",
            "registered_subjects": list(self.subjects),
            "instantiated_subjects": [],
            "subject_engine_instances": 0,
        }


def create_global_core() -> GlobalCore:
    return GlobalCore()


@lru_cache(maxsize=1)
def get_global_core() -> GlobalCore:
    """Return the lightweight compatibility facade; no subject engines are cached."""
    return create_global_core()
