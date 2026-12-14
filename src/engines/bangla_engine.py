"""Bangla language engine with optional BNLP-backed tokenization."""
from __future__ import annotations
from typing import Any
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.demand_driven_subject_engine import CapabilitySpec

def _analyze(payload: dict[str, Any]) -> dict[str, Any]:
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

class BanglaEngine(SourceGroundedSubjectEngine):
    def __init__(self):
        super().__init__("bangla", "Bangla", version="0.1.0")
        self.declare_capability(CapabilitySpec("text_analysis", "Tokenize Bangla text with BNLP when installed", lambda: _analyze, ("text",), version="0.1.0"))

def create_engine() -> BanglaEngine:
    return BanglaEngine()
