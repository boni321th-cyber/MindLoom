"""Engineering domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class EngineeringEngine(SourceGroundedSubjectEngine):
    """Broad Engineering engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("engineering", "Engineering", version="0.1.0")


def create_engine():
    return EngineeringEngine()
