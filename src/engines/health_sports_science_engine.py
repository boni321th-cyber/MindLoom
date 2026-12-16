"""Health & Sports Science domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class HealthSportsScienceEngine(SourceGroundedSubjectEngine):
    """Broad Health & Sports Science engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("health_sports_science", "Health & Sports Science", version="0.1.0")


def create_engine():
    return HealthSportsScienceEngine()
