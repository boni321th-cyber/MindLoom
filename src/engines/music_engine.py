"""Music learning engine with optional music21 score/chord analysis."""
from __future__ import annotations
from typing import Any
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.demand_driven_subject_engine import CapabilitySpec

def _analyze_chord(payload: dict[str, Any]) -> dict[str, Any]:
    notes = payload.get("notes")
    if not isinstance(notes, list) or not 1 <= len(notes) <= 16 or any(not isinstance(n, str) or len(n) > 8 for n in notes):
        return {"ok": False, "error": "notes_must_be_a_list_of_note_names"}
    try:
        from music21 import chord
        item = chord.Chord(notes)
        return {"ok": True, "notes": notes, "pitch_classes": [p.pitchClass for p in item.pitches],
                "normal_order": list(item.normalOrder), "common_name": item.commonName,
                "tool": "music21"}
    except ImportError:
        return {"ok": False, "error": "music21_unavailable",
                "install_hint": "Install the optional music21 dependency to enable chord analysis."}
    except Exception as exc:
        return {"ok": False, "error": "invalid_music_input", "detail": type(exc).__name__}

class MusicEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("music", "Music", version="0.1.0")
        self.declare_capability(CapabilitySpec("chord_analysis", "Analyze chord notes with music21", lambda: _analyze_chord, ("notes",), version="0.1.0"))

def create_engine() -> MusicEngine:
    return MusicEngine()
