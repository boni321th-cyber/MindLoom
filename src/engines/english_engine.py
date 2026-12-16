"""English language engine with deterministic text diagnostics and optional NLP adapters."""
from __future__ import annotations
import re
from src.engines.demand_driven_subject_engine import CapabilitySpec
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine

def _text_profile(p):
    text = p.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        return {"ok": False, "error": "text_required_or_too_long"}
    words = re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", text)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    syllable_estimate = None
    try:
        import spacy
        # Use an installed model only; never download one implicitly.
        model_name = p.get("spacy_model")
        if isinstance(model_name, str) and model_name and len(model_name) <= 80:
            nlp = spacy.load(model_name)
            doc = nlp(text)
            return {"ok": True, "word_count": len(words), "sentence_count": len(sentences),
                    "token_count": len(doc), "entities": [{"text": e.text, "label": e.label_} for e in doc.ents],
                    "nlp_model": model_name}
    except (ImportError, OSError, ValueError):
        pass
    return {"ok": True, "word_count": len(words), "sentence_count": len(sentences),
            "average_words_per_sentence": round(len(words) / len(sentences), 2) if sentences else 0,
            "unique_word_count": len({w.casefold() for w in words}),
            "syllable_estimate": syllable_estimate, "method": "standard-library lexical profile"}

class EnglishEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("english", "English", version="1.0.0")
        self.declare_capability(CapabilitySpec(
            "text_profile", "Analyze supplied English text length and lexical structure; optional spaCy model",
            lambda: _text_profile, ("text",), version="1.0.0"))

def create_engine():
    return EnglishEngine()
