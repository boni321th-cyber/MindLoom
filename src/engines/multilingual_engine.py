"""Shared multilingual text profiling engine; does not overclaim translation or TTS."""
from __future__ import annotations
from typing import Any
from functools import lru_cache
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.demand_driven_subject_engine import CapabilitySpec

@lru_cache(maxsize=1)
def _language_detector():
    from lingua import LanguageDetectorBuilder
    return LanguageDetectorBuilder.from_all_languages().build()


def _profile(payload: dict[str, Any]) -> dict[str, Any]:
    text = str(payload.get("text") or "")
    if not text.strip() or len(text) > 12000:
        return {"ok": False, "error": "text_required_or_too_long"}
    try:
        detector = _language_detector()
        detected = detector.detect_language_of(text)
        code = detected.iso_code_639_1.name.lower() if detected else "und"
        return {"ok": True, "language_code": code, "script": "detected_by_lingua",
                "tool": "Lingua", "text_preserved": True}
    except ImportError:
        ranges = {
            "Bengali": (0x0980, 0x09FF), "Arabic": (0x0600, 0x06FF),
            "Devanagari": (0x0900, 0x097F), "Cyrillic": (0x0400, 0x04FF),
            "Han": (0x4E00, 0x9FFF), "Hiragana_Katakana": (0x3040, 0x30FF),
            "Hangul": (0xAC00, 0xD7AF),
        }
        counts = {name: sum(start <= ord(ch) <= end for ch in text)
                  for name, (start, end) in ranges.items()}
        script = max(counts, key=counts.get) if any(counts.values()) else "Latin_or_other"
        return {"ok": True, "language_code": "und", "script": script,
                "tool": "unicode_script_fallback", "text_preserved": True,
                "limitations": ["Script detection is not reliable language identification. Install Lingua for language identification."]}

class MultilingualEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("multilingual", "Multilingual Language", version="0.1.0")
        self.declare_capability(CapabilitySpec("text_profile", "Identify language when Lingua is installed and otherwise detect script", lambda: _profile, ("text",), version="0.1.0"))

def create_engine() -> MultilingualEngine:
    return MultilingualEngine()
