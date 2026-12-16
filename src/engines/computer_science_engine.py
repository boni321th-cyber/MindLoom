"""Computer Science domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class ComputerScienceEngine(SourceGroundedSubjectEngine):
    """Broad Computer Science engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("computer_science", "Computer Science", version="0.1.0")


def create_engine():
    return ComputerScienceEngine()
