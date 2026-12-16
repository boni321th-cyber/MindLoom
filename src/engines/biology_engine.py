"""Unified Biology engine with data-independent sequence analysis tools.

No organism catalogue, chapter list, topic bank or sample biological facts are bundled.
"""
from __future__ import annotations

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.library_registry import load_library


def _normalise_sequence(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("sequence_must_be_text")
    sequence = "".join(value.upper().split()).replace("U", "T")
    if not sequence:
        raise ValueError("sequence_required")
    if len(sequence) > 2_000_000:
        raise ValueError("sequence_too_long")
    if any(base not in "ACGTN" for base in sequence):
        raise ValueError("sequence_contains_invalid_bases")
    return sequence


def _sequence_analysis(payload: dict) -> dict:
    try:
        sequence = _normalise_sequence(payload.get("sequence"))
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    from collections import Counter
    counts = Counter(sequence)
    counts = {base: counts.get(base, 0) for base in "ACGTN"}
    known = len(sequence) - counts["N"]
    gc = ((counts["G"] + counts["C"]) / known * 100) if known else None
    tool = "MindLoom standard-library implementation"
    try:
        bio_seq = load_library("Bio.Seq")
        seq = bio_seq.Seq(sequence)
        complement = str(seq.complement())
        reverse_complement = str(seq.reverse_complement())
        tool = "Biopython"
    except Exception:
        # The validated standard-library implementation remains a deterministic fallback.
        complement = sequence.translate(str.maketrans("ACGTN", "TGCAN"))
        reverse_complement = complement[::-1]
    return {
        "ok": True, "length_bases": len(sequence), "base_counts": counts,
        "known_bases": known, "ambiguous_bases": counts["N"],
        "gc_percent_of_known_bases": round(gc, 6) if gc is not None else None,
        "complement": complement, "reverse_complement": reverse_complement,
        "rna_transcript": sequence.replace("T", "U"), "tool": tool,
        "assumptions": ["Input is treated as a DNA sequence; U is normalized to T.",
                        "N denotes an unknown/ambiguous nucleotide and is excluded from GC percentage."],
    }


class BiologyEngine(SourceGroundedSubjectEngine):
    """One Biology engine; evidence-based knowledge plus reusable biological computation."""

    def __init__(self) -> None:
        super().__init__("biology", "Biology", version="1.2.0")
        self.declare_capability(CapabilitySpec(
            "dna_sequence_analysis", "Validate and analyze a supplied DNA sequence",
            lambda: _sequence_analysis, ("sequence",), version="1.1.0"))


def create_engine() -> BiologyEngine:
    return BiologyEngine()
