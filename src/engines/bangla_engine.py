"""Bangla language engine with script-aware text diagnostics."""
from __future__ import annotations
import re
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

_BN = re.compile(r"[\u0980-\u09FF]+")
def _text_profile(p):
    text = p.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        return {"ok": False, "error": "text_required_or_too_long"}
    words = re.findall(r"[\u0980-\u09FF]+", text)
    sentences = [s for s in re.split(r"[।!?]+", text) if s.strip()]
    return {"ok": True, "bangla_word_count": len(words),
            "sentence_count": len(sentences),
            "unique_word_count": len(set(words)),
            "bangla_character_count": len(_BN.findall(text)) and sum(len(x) for x in _BN.findall(text)) or 0,
            "method": "Unicode Bengali-block tokenization; morphology is not inferred"}

class BanglaEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("bangla", "Bangla", version="1.0.0")
        self.declare_capability(CapabilitySpec(
            "text_profile", "Analyze supplied Bangla-script text without inventing linguistic labels",
            lambda: _text_profile, ("text",), version="1.0.0"))

def create_engine():
    return BanglaEngine()
