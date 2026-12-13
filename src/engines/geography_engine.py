"""Single Geography subject engine with evidence-gated source knowledge.

No chapter list, topic list, or textbook facts are bundled. The engine answers
from traceable source passages explicitly ingested and approved by the caller.
"""
from __future__ import annotations

from typing import Any

from src.engines.demand_driven_subject_engine import (
    CapabilitySpec,
    DemandDrivenSubjectEngine,
)


class GeographyEngine(DemandDrivenSubjectEngine):
    """One unified Geography engine; chapters/topics are not engines."""

    def __init__(self) -> None:
        super().__init__("geography", "Geography", version="0.2.0")
        self._knowledge: dict[str, dict[str, Any]] = {}
        self.declare_capability(
            CapabilitySpec(
                "knowledge_search",
                "Search approved, traceable Geography source passages",
                loader=lambda: self._search,
                required_fields=("query",),
                version="0.2.0",
            )
        )

    def ingest_source_passages(
        self, passages: list[dict[str, Any]]
    ) -> dict[str, int]:
        accepted = rejected = 0
        for item in passages:
            if not isinstance(item, dict):
                rejected += 1
                continue
            passage = str(item.get("text", "")).strip()
            source = item.get("source")
            if (
                not passage
                or not isinstance(source, dict)
                or not str(source.get("title", "")).strip()
                or not str(source.get("locator", "")).strip()
            ):
                rejected += 1
                continue
            passage_id = str(item.get("id", "")).strip()
            if not passage_id:
                rejected += 1
                continue
            self._knowledge[passage_id] = {
                "id": passage_id,
                "text": passage,
                "source": dict(source),
                "review_status": "pending",
            }
            accepted += 1
        return {
            "accepted": accepted,
            "rejected": rejected,
            "stored": len(self._knowledge),
        }

    def review_passage(self, passage_id: str, approved: bool) -> bool:
        passage = self._knowledge.get(str(passage_id))
        if passage is None:
            return False
        passage["review_status"] = "approved" if approved else "rejected"
        return True

    def _search(self, payload: dict[str, Any]) -> dict[str, Any]:
        query = str(payload.get("query", "")).strip().casefold()
        if not query:
            return {"ok": False, "error": "query_required"}
        matches = [
            item
            for item in self._knowledge.values()
            if item["review_status"] == "approved"
            and query in item["text"].casefold()
        ]
        return {
            "ok": True,
            "matches": matches,
            "coverage": "approved_source_passages",
            "warning": None if matches else (
                "No approved Geography source passage matches. "
                "Do not invent textbook facts."
            ),
        }

    def coverage(self) -> dict[str, Any]:
        approved = sum(
            item["review_status"] == "approved"
            for item in self._knowledge.values()
        )
        pending = sum(
            item["review_status"] == "pending"
            for item in self._knowledge.values()
        )
        return {
            "subject": self.subject_id,
            "approved_passages": approved,
            "pending_passages": pending,
            "status": "source_gated",
        }


def create_engine() -> GeographyEngine:
    return GeographyEngine()
