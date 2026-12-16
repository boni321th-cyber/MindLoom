"""Philosophy & Ethics domain engine; no fixed curriculum or seeded topic knowledge."""
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.cross_discipline_capabilities import register_discipline_capabilities


class PhilosophyEthicsEngine(SourceGroundedSubjectEngine):
    """Broad Philosophy & Ethics engine with reviewed-source retrieval and question-driven routing."""

    def __init__(self):
        super().__init__("philosophy_ethics", "Philosophy & Ethics", version="0.1.0")
        register_discipline_capabilities(self)


def create_engine():
    return PhilosophyEthicsEngine()
