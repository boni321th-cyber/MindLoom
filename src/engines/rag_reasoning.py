"""Shared evidence retrieval and conservative cross-source comparison."""
from __future__ import annotations

import re
from typing import Any

from src.engines.rag_knowledge_base import RAGKnowledgeBase, _tokens


def compare_evidence(matches: list[dict[str, Any]]) -> dict[str, Any]:
    """Flag potentially conflicting numeric statements; never silently pick a winner."""
    conflicts = []
    negations = {"not", "no", "never", "without", "cannot", "isn't", "doesn't",
                 "না", "নয়", "নয়", "নেই", "নাই"}
    for index, left in enumerate(matches):
        left_terms = set(_tokens(left.get("content", "")))
        left_numbers = set(re.findall(r"(?<!\w)[+-]?\d+(?:[.,]\d+)?%?", left.get("content", "")))
        for right in matches[index + 1:]:
            right_terms = set(_tokens(right.get("content", "")))
            right_numbers = set(re.findall(r"(?<!\w)[+-]?\d+(?:[.,]\d+)?%?", right.get("content", "")))
            shared = left_terms & right_terms
            numeric_conflict = bool(left_numbers and right_numbers and left_numbers != right_numbers)
            polarity_conflict = bool((set(_tokens(left.get("content", ""))) & negations)
                                     != (set(_tokens(right.get("content", ""))) & negations))
            if len(shared) >= 3 and (numeric_conflict or polarity_conflict):
                conflicts.append({
                    "left_chunk_id": left.get("chunk_id"),
                    "right_chunk_id": right.get("chunk_id"),
                    "shared_terms": sorted(shared)[:12],
                    "left_numbers": sorted(left_numbers),
                    "right_numbers": sorted(right_numbers),
                    "conflict_signals": [
                        signal for signal, detected in
                        (("different_numeric_values", numeric_conflict),
                         ("different_negation_polarity", polarity_conflict)) if detected
                    ],
                    "status": "potential_conflict_requires_contextual_review",
                })
    return {"has_potential_conflicts": bool(conflicts), "conflicts": conflicts}


class SharedRAGReasoner:
    """Single retrieval pipeline shared across all subject engines."""

    def __init__(self, knowledge_base: RAGKnowledgeBase | None = None):
        self.store = knowledge_base or RAGKnowledgeBase()

    def retrieve(self, question: str, subject: str | None = None, limit: int = 8) -> dict[str, Any]:
        result = self.store.retrieve(question, subject, limit)
        matches = result.get("matches", [])
        comparison = compare_evidence(matches)
        citations = [{
            "id": item["chunk_id"],
            "title": item["source"]["title"],
            "filename": item["source"]["filename"],
            "locator": item["source"]["locator"],
            "document_sha256": item["source"]["document_sha256"],
            "reviewer": item["review"]["reviewer"],
        } for item in matches]
        context = "\n\n".join(
            f"[SOURCE {i + 1}: {item['source']['title']} — {item['source']['locator']}]\n{item['content']}"
            for i, item in enumerate(matches)
        )
        return {**result, "comparison": comparison, "citations": citations,
                "context": context[:12000],
                "evidence_policy": "Only explicitly approved chunks are eligible; retrieval similarity is not truth."}
