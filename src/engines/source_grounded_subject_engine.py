"""Shared evidence store for unified subject engines.

This module contains no curriculum, chapter, topic, lesson, or sample facts.
Subject engines accept only explicitly supplied, traceable source passages.
"""
from __future__ import annotations

import hashlib
from threading import RLock
from typing import Any

from src.engines.demand_driven_subject_engine import (
    CapabilitySpec,
    DemandDrivenSubjectEngine,
)


class SourceGroundedSubjectEngine(DemandDrivenSubjectEngine):
    """One subject engine with auditable, approval-gated source knowledge."""

    def __init__(self, subject_id: str, display_name: str, version: str = "1.0") -> None:
        super().__init__(subject_id, display_name, version)
        self._knowledge: dict[str, dict[str, Any]] = {}
        self._knowledge_lock = RLock()
        self.declare_capability(
            CapabilitySpec(
                "knowledge_search",
                f"Search approved, traceable {display_name} source passages",
                loader=lambda: self._search_knowledge,
                required_fields=("query",),
                version="1.0",
            )
        )

    def ingest_source_passages(self, passages: list[dict[str, Any]]) -> dict[str, Any]:
        accepted = rejected = duplicates = 0
        with self._knowledge_lock:
            for item in passages:
                if not isinstance(item, dict):
                    rejected += 1
                    continue
                passage_id = str(item.get("id", "")).strip()
                passage_text = str(item.get("text", "")).strip()
                source = item.get("source")
                if (
                    not passage_id
                    or not passage_text
                    or not isinstance(source, dict)
                    or not str(source.get("title", "")).strip()
                    or not str(source.get("locator", "")).strip()
                ):
                    rejected += 1
                    continue
                digest = hashlib.sha256(passage_text.encode("utf-8")).hexdigest()
                existing = self._knowledge.get(passage_id)
                if existing:
                    if existing["content_sha256"] == digest and existing["source"] == source:
                        duplicates += 1
                    else:
                        rejected += 1
                    continue
                self._knowledge[passage_id] = {
                    "id": passage_id,
                    "text": passage_text,
                    "source": dict(source),
                    "content_sha256": digest,
                    "review_status": "pending",
                }
                accepted += 1
        return {
            "accepted": accepted,
            "rejected": rejected,
            "duplicates": duplicates,
            "stored": len(self._knowledge),
        }

    def review_passage(self, passage_id: str, approved: bool) -> bool:
        with self._knowledge_lock:
            passage = self._knowledge.get(str(passage_id))
            if passage is None:
                return False
            passage["review_status"] = "approved" if approved else "rejected"
            return True

    def _search_knowledge(self, payload: dict[str, Any]) -> dict[str, Any]:
        query = str(payload.get("query", "")).strip().casefold()
        if not query:
            return {"ok": False, "error": "query_required"}
        with self._knowledge_lock:
            matches = [
                {
                    "id": item["id"],
                    "text": item["text"],
                    "source": dict(item["source"]),
                    "content_sha256": item["content_sha256"],
                }
                for item in self._knowledge.values()
                if item["review_status"] == "approved"
                and query in item["text"].casefold()
            ]
            approved_count = sum(
                item["review_status"] == "approved"
                for item in self._knowledge.values()
            )
        return {
            "ok": True,
            "matches": matches,
            "coverage": "approved_source_passages",
            "approved_passage_count": approved_count,
            "warning": None if matches else (
                "No approved source passage matches. Do not invent subject facts."
            ),
        }

    def coverage(self) -> dict[str, Any]:
        with self._knowledge_lock:
            counts = {
                state: sum(
                    item["review_status"] == state
                    for item in self._knowledge.values()
                )
                for state in ("pending", "approved", "rejected")
            }
        return {
            "subject": self.subject_id,
            "total_passages": sum(counts.values()),
            "approved_passages": counts["approved"],
            "pending_passages": counts["pending"],
            "rejected_passages": counts["rejected"],
            "status": "source_gated",
        }
