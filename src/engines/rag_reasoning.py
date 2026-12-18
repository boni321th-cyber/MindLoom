"""Shared evidence retrieval and conservative cross-source comparison."""
from __future__ import annotations

import re
from typing import Any

from src.engines.rag_knowledge_base import RAGKnowledgeBase, _tokens


def compare_evidence(matches: list[dict[str, Any]]) -> dict[str, Any]:
    """Flag potential conflicts in a bounded set of well-formed passages."""
    if not isinstance(matches, list):
        return {"ok": False, "status": "invalid_matches", "has_potential_conflicts": False,
                "conflicts": []}
    if len(matches) > 30:
        return {"ok": False, "status": "too_many_matches", "has_potential_conflicts": False,
                "conflicts": []}
    normalized = []
    for item in matches:
        if not isinstance(item, dict):
            return {"ok": False, "status": "invalid_match_record",
                    "has_potential_conflicts": False, "conflicts": []}
        content = item.get("content")
        if not isinstance(content, str) or len(content) > 200_000:
            return {"ok": False, "status": "invalid_match_content",
                    "has_potential_conflicts": False, "conflicts": []}
        normalized.append((item, content))
    conflicts = []
    negations = {"not", "no", "never", "without", "cannot", "isn't", "doesn't",
                 "না", "নয়", "নয়", "নেই", "নাই"}
    token_sets = [set(_tokens(content)) for _, content in normalized]
    number_sets = [
        set(re.findall(r"(?<!\w)[+-]?\d+(?:[.,]\d+)?%?", content))
        for _, content in normalized
    ]
    negation_sets = [tokens & negations for tokens in token_sets]
    for index, (left, _) in enumerate(normalized):
        for right_index in range(index + 1, len(normalized)):
            right = normalized[right_index][0]
            shared = token_sets[index] & token_sets[right_index]
            numeric_conflict = bool(number_sets[index] and number_sets[right_index]
                                    and number_sets[index] != number_sets[right_index])
            polarity_conflict = negation_sets[index] != negation_sets[right_index]
            if len(shared) >= 3 and (numeric_conflict or polarity_conflict):
                conflicts.append({
                    "left_chunk_id": left.get("chunk_id"),
                    "right_chunk_id": right.get("chunk_id"),
                    "shared_terms": sorted(shared)[:12],
                    "left_numbers": sorted(number_sets[index]),
                    "right_numbers": sorted(number_sets[right_index]),
                    "conflict_signals": [
                        signal for signal, detected in
                        (("different_numeric_values", numeric_conflict),
                         ("different_negation_polarity", polarity_conflict)) if detected
                    ],
                    "status": "potential_conflict_requires_contextual_review",
                })
    return {"ok": True, "has_potential_conflicts": bool(conflicts), "conflicts": conflicts}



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
