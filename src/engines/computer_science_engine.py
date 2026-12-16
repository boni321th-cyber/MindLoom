"""Computer Science engine with bounded, non-executing source analysis."""
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.python_static_analysis import analyze_python_source
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


class ComputerScienceEngine(SourceGroundedSubjectEngine):
    """Question-driven CS engine with a deterministic Python static-analysis tool."""

    def __init__(self):
        super().__init__("computer_science", "Computer Science", version="0.2.0")
        self.declare_capability(CapabilitySpec(
            "python_static_analysis",
            "Inspect Python syntax, structure, function complexity and sensitive API usage without executing code",
            loader=lambda: analyze_python_source,
            required_fields=("code",),
            version="1.0",
        ))


def create_engine():
    return ComputerScienceEngine()
