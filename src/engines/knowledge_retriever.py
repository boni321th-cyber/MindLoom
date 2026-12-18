"""Local evidence retrieval with explicit provenance.

Only files placed under knowledge/<subject>/ are considered local course evidence.
This module does not treat arbitrary web/model output as verified source material.
"""
from __future__ import annotations

import hashlib
import itertools
import re
from pathlib import Path
from typing import Optional


_MIN_CHARS = 120
_MAX_CHARS = 4000
_PLACEHOLDERS = ("পাঠ্যবই থেকে", "এখানে এই লাইনের নিচে")
_MAX_QUERY_CHARS = 4096
_MAX_SCAN_FILES = 200
_MAX_SCAN_BYTES = 20_000_000
_MAX_FILE_BYTES = 2_000_000


def _normalize(value: str) -> str:
    return " ".join(str(value or "").lower().replace("-", " ").replace("_", " ").split())


class KnowledgeRetriever:
    """Retrieve a matching local note and report exactly where it came from."""

    def __init__(self, knowledge_dir: Optional[str] = None):
        self.root = (Path(knowledge_dir) if knowledge_dir else
                     Path(__file__).resolve().parents[2] / "knowledge").resolve()

    def retrieve(self, subject: str, question: str) -> dict:
        if not isinstance(subject, str) or not isinstance(question, str):
            return {"ok": False, "found": False, "status": "invalid_input", "evidence": None}
        if len(subject) > 64 or len(question) > _MAX_QUERY_CHARS:
            return {"ok": False, "found": False, "status": "query_too_long", "evidence": None}
        subject = _normalize(subject)
        question_n = _normalize(question)
        if not subject or not question_n:
            return {"ok": True, "found": False, "status": "missing_query", "evidence": None}
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", subject):
            return {"ok": True, "found": False, "status": "invalid_subject", "evidence": None}

        folder = self.root / subject
        if folder.is_symlink() or not folder.is_dir():
            return {"ok": True, "found": False, "status": "no_local_subject_notes", "evidence": None}
        try:
            folder.resolve().relative_to(self.root)
        except (OSError, ValueError):
            return {"ok": True, "found": False, "status": "invalid_subject", "evidence": None}

        candidates = sorted(itertools.islice(
            itertools.chain(folder.glob("*.md"), folder.glob("*.txt")),
            _MAX_SCAN_FILES + 1,
        ))
        truncated = len(candidates) > _MAX_SCAN_FILES
        candidates = candidates[:_MAX_SCAN_FILES]
        scanned_bytes = 0
        for path in candidates:
            if path.is_symlink():
                continue
            try:
                size = path.stat().st_size
                if size > _MAX_FILE_BYTES or scanned_bytes + size > _MAX_SCAN_BYTES:
                    truncated = True
                    continue
                raw = path.read_text(encoding="utf-8-sig")
                scanned_bytes += size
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

        return {"ok": True, "found": False,
                "status": "partial_search_no_match" if truncated else "no_matching_local_note",
                "evidence": None, "files_scanned": len(candidates),
                "bytes_scanned": scanned_bytes, "scan_truncated": truncated}
