"""Unified Geography expert engine backed by the NCTB 2026 textbook map.

The chapter index is curriculum metadata, not a claim that all chapter facts
have been ingested or verified. Detailed answers require retrieved source text.
"""
from __future__ import annotations

from typing import Any

from src.engines.demand_driven_subject_engine import (
    CapabilitySpec,
    DemandDrivenSubjectEngine,
)

TEXTBOOK_SOURCE = {
    "title": "ভূগোল ও পরিবেশ",
    "level": "নবম ও দশম শ্রেণি",
    "publisher": "জাতীয় শিক্ষাক্রম ও পাঠ্যপুস্তক বোর্ড, বাংলাদেশ",
    "edition": "২০২৬ শিক্ষাবর্ষের জন্য পরিমার্জিত",
    "file": "Secondary (BV)-2026_Class 9-10_Bhugol_compressed.pdf",
    "toc_pdf_page": 6,
    "source_status": "toc_verified; chapter_content_not_yet_ingested",
}

CHAPTERS = (
    {"number": 1, "title_bn": "ভূগোল ও পরিবেশ", "pages": "১–৭"},
    {"number": 2, "title_bn": "মহাবিশ্ব ও আমাদের পৃথিবী", "pages": "৮–৩০"},
    {"number": 3, "title_bn": "মানচিত্র গঠন ও ব্যবহার", "pages": "৩১–৪৬"},
    {"number": 4, "title_bn": "পৃথিবীর অভ্যন্তরীণ ও বাহ্যিক গঠন", "pages": "৪৭–৬৮"},
    {"number": 5, "title_bn": "বায়ুমণ্ডল", "pages": "৬৯–৯০"},
    {"number": 6, "title_bn": "বারিমণ্ডল", "pages": "৯১–১০৪"},
    {"number": 7, "title_bn": "জনসংখ্যা", "pages": "১০৫–১২৫"},
    {"number": 8, "title_bn": "মানববসতি", "pages": "১২৬–১৩৭"},
    {"number": 9, "title_bn": "সম্পদ ও অর্থনৈতিক কার্যাবলি", "pages": "১৩৮–১৪৬"},
    {"number": 10, "title_bn": "বাংলাদেশের ভৌগোলিক বিবরণ", "pages": "১৪৭–১৬৩"},
    {"number": 11, "title_bn": "বাংলাদেশের সম্পদ ও শিল্প", "pages": "১৬৪–১৮৪"},
    {"number": 12, "title_bn": "বাংলাদেশের যোগাযোগ ব্যবস্থা ও বাণিজ্য", "pages": "১৮৫–১৯৭"},
    {"number": 13, "title_bn": "বাংলাদেশের উন্নয়ন কর্মকাণ্ড ও পরিবেশের ভারসাম্য", "pages": "১৯৮–২০৭"},
    {"number": 14, "title_bn": "বাংলাদেশের প্রাকৃতিক দুর্যোগ", "pages": "২০৮–২২৪"},
    {"number": 15, "title_bn": "টেকসই উন্নয়ন-অভীষ্ট (এসডিজি)", "pages": "২২৫–২৩২"},
)


def _chapter_lookup(payload: dict[str, Any]) -> dict[str, Any]:
    query = str(payload.get("query", "")).strip().casefold()
    if not query:
        return {"ok": False, "error": "query_required"}
    matches = [
        chapter for chapter in CHAPTERS
        if query in chapter["title_bn"].casefold()
        or query == str(chapter["number"])
        or query in str(chapter["number"])
    ]
    return {
        "ok": True,
        "matches": matches,
        "source": TEXTBOOK_SOURCE,
        "coverage": "chapter_index_only",
        "warning": "Chapter listing is verified from the table of contents; detailed lesson content has not yet been ingested.",
    }


class GeographyEngine(DemandDrivenSubjectEngine):
    """Single Geography engine for all chapters, topics and lesson requests."""

    def __init__(self) -> None:
        super().__init__("geography", "Geography", version="0.1.0")
        self.declare_capability(CapabilitySpec(
            capability_id="chapter_lookup",
            description="Search the verified NCTB 2026 Geography chapter index",
            loader=lambda: _chapter_lookup,
            required_fields=("query",),
            version="0.1.0",
        ))

    def curriculum_manifest(self) -> dict[str, Any]:
        return {
            "subject": self.subject_id,
            "source": TEXTBOOK_SOURCE,
            "chapter_count": len(CHAPTERS),
            "chapters": [dict(chapter) for chapter in CHAPTERS],
            "content_status": "chapter_index_only",
        }


def create_engine() -> GeographyEngine:
    """Factory returning the one unified Geography engine."""
    return GeographyEngine()
