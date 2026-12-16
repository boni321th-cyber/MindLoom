"""Psychology domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class PsychologyEngine(SourceGroundedSubjectEngine):
    """Broad Psychology engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("psychology", "Psychology", version="0.1.0")


def create_engine():
    return PsychologyEngine()
