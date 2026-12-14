"""English language engine with optional spaCy/NLTK adapters."""
from __future__ import annotations
from typing import Any
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.demand_driven_subject_engine import CapabilitySpec

def _analyze(payload: dict[str, Any]) -> dict[str, Any]:
    text = str(payload.get("text") or "").strip()
    if not text or len(text) > 12000:
        return {"ok": False, "error": "text_required_or_too_long"}
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
        doc = nlp(text)
        return {"ok": True, "language": "en", "tokens": [t.text for t in doc],
                "sentences": [s.text for s in doc.sents],
                "entities": [{"text": e.text, "label": e.label_} for e in doc.ents],
                "tool": "spaCy"}
    except (ImportError, OSError):
        try:
            import nltk
            tokens = nltk.word_tokenize(text)
            return {"ok": True, "language": "en", "tokens": tokens,
                    "token_count": len(tokens), "tool": "NLTK"}
        except (ImportError, LookupError):
            return {"ok": True, "language": "en", "tokens": text.split(),
                    "token_count": len(text.split()), "tool": "basic_fallback",
                    "limitations": ["Install spaCy with an English model or NLTK data for advanced NLP."]}

class EnglishEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("english", "English", version="0.1.0")
        self.declare_capability(CapabilitySpec("text_analysis", "Analyze English text with spaCy or NLTK when available", lambda: _analyze, ("text",), version="0.1.0"))

def create_engine() -> EnglishEngine:
    return EnglishEngine()
