"""Shared music-analysis capability adapter; no subject engine instance."""
from __future__ import annotations
from typing import Any


def _chord_analysis(payload: dict[str, Any]) -> dict[str, Any]:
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
