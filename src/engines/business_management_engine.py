"""Business & Management domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class BusinessManagementEngine(SourceGroundedSubjectEngine):
    """Broad Business & Management engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("business_management", "Business & Management", version="0.1.0")


def create_engine():
    return BusinessManagementEngine()
