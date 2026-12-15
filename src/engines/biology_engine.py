"""Unified Biology engine with data-independent sequence analysis tools.

No organism catalogue, chapter list, topic bank or sample biological facts are bundled.
"""
from __future__ import annotations

from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine


def _normalise_sequence(value: object) -> str:
    sequence = "".join(str(value or "").upper().split()).replace("U", "T")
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
    complement = str.maketrans("ACGTN", "TGCAN")
    return {
        "ok": True, "length_bases": len(sequence), "base_counts": counts,
        "known_bases": known, "ambiguous_bases": counts["N"],
        "gc_percent_of_known_bases": round(gc, 6) if gc is not None else None,
        "complement": sequence.translate(complement),
        "reverse_complement": sequence.translate(complement)[::-1],
        "rna_transcript": sequence.replace("T", "U"),
        "assumptions": ["Input is treated as a DNA sequence; U is normalized to T.",
                        "N denotes an unknown/ambiguous nucleotide and is excluded from GC percentage."],
    }


def _biopython_sequence_analysis(payload: dict) -> dict:
    """Use Biopython's Seq implementation for a validated DNA translation."""
    try:
        from Bio.Seq import Seq
        sequence = _normalise_sequence(payload.get("sequence"))
        if "N" in sequence:
            return {"ok": False, "error": "ambiguous_bases_prevent_unambiguous_translation"}
        frame = payload.get("frame", 0)
        if isinstance(frame, bool) or frame not in (0, 1, 2):
            return {"ok": False, "error": "frame_must_be_0_1_or_2"}
        coding = sequence[frame:]
        usable = len(coding) - (len(coding) % 3)
        translated = str(Seq(coding[:usable]).translate(to_stop=False)) if usable else ""
        return {"ok": True, "frame": frame, "coding_length_bases": usable,
                "amino_acid_sequence": translated, "trailing_bases_ignored": len(coding)-usable,
                "tool": "Biopython Bio.Seq",
                "note": "Assumes coding strand and standard genetic code."}
    except ImportError:
        return {"ok": False, "error": "biopython_unavailable"}
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid_dna_translation_input"}

class BiologyEngine(SourceGroundedSubjectEngine):
    """One Biology engine; evidence-based knowledge plus reusable biological computation."""

    def __init__(self) -> None:
        super().__init__("biology", "Biology", version="1.1.0")
        self.declare_capability(CapabilitySpec(
            "dna_translation", "Translate a supplied coding DNA sequence using Biopython",
            lambda: _biopython_sequence_analysis, ("sequence",), version="1.0.0"))
        self.declare_capability(CapabilitySpec(
            "dna_sequence_analysis", "Validate and analyze a supplied DNA sequence",
            lambda: _sequence_analysis, ("sequence",), version="1.0.0"))


def create_engine() -> BiologyEngine:
    return BiologyEngine()
