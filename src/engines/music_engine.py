"""Music theory engine with deterministic MIDI pitch/frequency conversion."""
from __future__ import annotations
import math
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _midi_pitch(p):
    try:
        note = p["midi_note"]
        tuning = p.get("concert_a_hz", 440.0)
        if isinstance(note, bool) or isinstance(tuning, bool):
            raise ValueError
        numeric_note = float(note)
        tuning = float(tuning)
        if (not math.isfinite(numeric_note) or not numeric_note.is_integer()
                or not math.isfinite(tuning) or tuning <= 0):
            raise ValueError
        note = int(numeric_note)
        if note < 0 or note > 127:
            raise ValueError
        frequency = tuning * (2 ** ((note - 69) / 12))
        names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
        return {"ok": True, "midi_note": note, "note_name": f"{names[note % 12]}{note // 12 - 1}",
                "frequency_hz": frequency, "concert_a_hz": tuning,
                "formula": "f = A4 × 2^((n − 69)/12)"}
    except (KeyError, TypeError, ValueError, OverflowError):
        return {"ok": False, "error": "midi_note_must_be_an_integer_0_to_127_and_tuning_positive"}

class MusicEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("music", "Music", version="1.0.0")
        self.declare_capability(CapabilitySpec(
            "midi_pitch_frequency", "Convert MIDI note number to equal-tempered pitch and frequency",
            lambda: _midi_pitch, ("midi_note",), version="1.0.0"))

def create_engine():
    return MusicEngine()
