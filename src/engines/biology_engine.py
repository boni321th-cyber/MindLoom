"""Single Biology expert engine with evidence-gated knowledge and lazy tools.

No textbook facts are embedded here. Biology explanations become available only
from approved, traceable source passages; the engine never fabricates coverage.
"""
from __future__ import annotations
from typing import Any
from src.engines.demand_driven_subject_engine import CapabilitySpec, DemandDrivenSubjectEngine

class BiologyEngine(DemandDrivenSubjectEngine):
    def __init__(self) -> None:
        super().__init__("biology", "Biology", version="0.1.0")
        self._knowledge: dict[str, dict[str, Any]] = {}
        self.declare_capability(CapabilitySpec("knowledge_search", "Search approved Biology source passages",
            loader=lambda: self._search, required_fields=("query",)))

    def ingest_source_passages(self, passages: list[dict[str, Any]]) -> dict[str, Any]:
        accepted, rejected = 0, 0
        for item in passages:
            if not isinstance(item, dict): rejected += 1; continue
            text = str(item.get("text", "")).strip()
            source = item.get("source")
            if not text or not isinstance(source, dict) or not source.get("title") or not source.get("locator"):
                rejected += 1; continue
            key = str(item.get("id", "")).strip()
            if not key:
                rejected += 1
                continue
            self._knowledge[key] = {"id": key, "text": text, "source": dict(source),
                                    "review_status": item.get("review_status", "pending")}
            accepted += 1
        return {"accepted": accepted, "rejected": rejected, "stored": len(self._knowledge)}

    def review_passage(self, passage_id: str, approved: bool) -> bool:
        passage = self._knowledge.get(str(passage_id))
        if passage is None:
            return False
        passage["review_status"] = "approved" if approved else "rejected"
        return True

    def _search(self, payload: dict[str, Any]) -> dict[str, Any]:
        query = str(payload.get("query", "")).strip().casefold()
        if not query: return {"ok": False, "error": "query_required"}
        hits = [p for p in self._knowledge.values()
                if query in p["text"].casefold() and p["review_status"] == "approved"]
        return {"ok": True, "matches": hits, "coverage": "source_passages",
                "warning": None if hits else "No approved source passage matches; do not generate a factual answer."}

    def coverage(self) -> dict[str, Any]:
        return {"subject": self.subject_id, "approved_passages": sum(
            p["review_status"] == "approved" for p in self._knowledge.values()),
            "pending_passages": sum(p["review_status"] != "approved" for p in self._knowledge.values()),
            "status": "source_gated"}
def create_engine() -> BiologyEngine: return BiologyEngine()
