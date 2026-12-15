"""Shared language-processing capabilities; no subject engine instances."""
from __future__ import annotations
from functools import lru_cache
from typing import Any


def _bangla_analysis(payload: dict[str, Any]) -> dict[str, Any]:
    text = str(payload.get("text") or "").strip()
    if not text or len(text) > 12000:
        return {"ok": False, "error": "text_required_or_too_long"}
    try:
        from bnlp import BasicTokenizer
        tokens = BasicTokenizer().tokenize(text)
        tool = "BNLP"
    except ImportError:
        tokens = text.split()
        tool = "basic_unicode_whitespace_fallback"
    return {"ok": True, "language": "bn", "tokens": tokens,
            "token_count": len(tokens), "tool": tool,
            "limitations": ["Grammar and spelling decisions require an approved Bangla lexicon and reviewed rules."]}


def _english_analysis(payload: dict[str, Any]) -> dict[str, Any]:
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
            tokens = text.split()
            return {"ok": True, "language": "en", "tokens": tokens,
                    "token_count": len(tokens), "tool": "basic_fallback",
                    "limitations": ["Install spaCy with an English model or NLTK data for advanced NLP."]}


@lru_cache(maxsize=1)
def _language_detector():
    from lingua import LanguageDetectorBuilder
    return LanguageDetectorBuilder.from_all_languages().build()


def _multilingual_profile(payload: dict[str, Any]) -> dict[str, Any]:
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
