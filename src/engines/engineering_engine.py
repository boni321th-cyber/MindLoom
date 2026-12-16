"""Engineering domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.cross_discipline_capabilities import register_discipline_capabilities


class EngineeringEngine(SourceGroundedSubjectEngine):
    """Broad Engineering engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("engineering", "Engineering", version="0.1.0")
        register_discipline_capabilities(self)


def create_engine():
    return EngineeringEngine()
