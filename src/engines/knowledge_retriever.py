"""Local evidence retrieval with explicit provenance.

Only files placed under knowledge/<subject>/ are considered local course evidence.
This module does not treat arbitrary web/model output as verified source material.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Optional


_MIN_CHARS = 120
_MAX_CHARS = 4000
_PLACEHOLDERS = ("পাঠ্যবই থেকে", "এখানে এই লাইনের নিচে")


def _normalize(value: str) -> str:
    return " ".join(str(value or "").lower().replace("-", " ").replace("_", " ").split())


class KnowledgeRetriever:
    """Retrieve a matching local note and report exactly where it came from."""

    def __init__(self, knowledge_dir: Optional[str] = None):
        self.root = Path(knowledge_dir) if knowledge_dir else Path(__file__).resolve().parents[2] / "knowledge"

    def retrieve(self, subject: str, question: str) -> dict:
        subject = _normalize(subject)
        question_n = _normalize(question)
        if not subject or not question_n:
            return {"ok": True, "found": False, "status": "missing_query", "evidence": None}
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", subject):
            return {"ok": True, "found": False, "status": "invalid_subject", "evidence": None}

        folder = self.root / subject
        if not folder.is_dir():
            return {"ok": True, "found": False, "status": "no_local_subject_notes", "evidence": None}

        candidates = sorted(list(folder.glob("*.md")) + list(folder.glob("*.txt")))
        for path in candidates:
            try:
                raw = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError):
                continue

            first, _, rest = raw.partition("\n")
            keys = [path.stem.replace("-", " ").replace("_", " ")]
            body = raw
            if first.strip().lower().startswith("topics:"):
                keys.extend(first.split(":", 1)[1].split(","))
                body = rest

            if not any(
                key and (key in question_n or question_n in key)
                for key in (_normalize(k) for k in keys)
            ):
                continue

            clean = body.strip()
            if len(_normalize(clean)) < _MIN_CHARS or any(mark in clean for mark in _PLACEHOLDERS):
                return {
                    "ok": True, "found": False, "status": "matching_note_is_incomplete",
                    "evidence": None,
                    "rejected_source": path.name,
                }

            digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            evidence = {
                "content": clean[:_MAX_CHARS],
                "source_type": "local_course_note",
                "source_name": path.name,
                "source_path": path.relative_to(self.root).as_posix(),
                "sha256": digest,
                "verified_by": "repository_placement_only",
                "verification_note": (
                    "Repository location identifies this as course material; "
                    "the file does not itself prove a teacher review unless the repository workflow enforces that."
                ),
            }
            return {"ok": True, "found": True, "status": "local_note_found", "evidence": evidence}

        return {"ok": True, "found": False, "status": "no_matching_local_note", "evidence": None}
