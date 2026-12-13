"""Unified Geography subject engine; all factual knowledge is source-ingested."""
from __future__ import annotations

from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class GeographyEngine(SourceGroundedSubjectEngine):
    """One Geography expert engine; no bundled chapters, topics, or sample facts."""

    def __init__(self) -> None:
        super().__init__("geography", "Geography", version="1.0.0")


def create_engine() -> GeographyEngine:
    return GeographyEngine()
