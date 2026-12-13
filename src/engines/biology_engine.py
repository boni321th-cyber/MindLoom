"""Unified Biology subject engine; all factual knowledge is source-ingested."""
from __future__ import annotations

from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class BiologyEngine(SourceGroundedSubjectEngine):
    """One Biology expert engine; no bundled chapters, topics, or sample facts."""

    def __init__(self) -> None:
        super().__init__("biology", "Biology", version="1.0.0")


def create_engine() -> BiologyEngine:
    return BiologyEngine()
