"""Page-aware PDF and OCR ingestion with provenance and fail-closed limits."""
from __future__ import annotations
import hashlib
import re
from pathlib import Path
from typing import Callable, Any

_MAX_PDF_BYTES = 25 * 1024 * 1024
_MAX_PAGES = 500
_MAX_PAGE_CHARS = 20_000
_MIN_TEXT_CHARS = 24

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

class PDFKnowledgeIngestion:
    """Extract page-addressable PDF text; optional OCR callback handles scanned pages."""
    def __init__(self, ocr_page: Callable[[Any, int], str] | None = None, max_pages: int = _MAX_PAGES):
        if ocr_page is not None and not callable(ocr_page):
            raise TypeError("ocr_page must be callable or None.")
        if isinstance(max_pages, bool) or not isinstance(max_pages, int):
            raise TypeError("max_pages must be an integer.")
        self.ocr_page = ocr_page
        self.max_pages = max(1, min(max_pages, _MAX_PAGES))

    def ingest(self, file_path: str | Path, *, source_title: str | None = None, subject: str | None = None) -> dict:
        if not isinstance(file_path, (str, Path)) or not str(file_path).strip():
            return {"ok": False, "status": "invalid_or_missing_file", "pages": []}
        if source_title is not None and (not isinstance(source_title, str)
                or not source_title.strip() or len(source_title) > 1000):
            return {"ok": False, "status": "invalid_source_title", "pages": []}
        if subject is not None and (not isinstance(subject, str)
                or not subject.strip() or len(subject) > 32
                or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", subject.strip())):
            return {"ok": False, "status": "invalid_subject", "pages": []}
        path = Path(file_path)
        if path.suffix.lower() != ".pdf":
            return {"ok": False, "status": "unsupported_file", "pages": []}
        try:
            if not path.is_file() or path.is_symlink():
                return {"ok": False, "status": "invalid_or_missing_file", "pages": []}
            if path.stat().st_size > _MAX_PDF_BYTES:
                return {"ok": False, "status": "file_too_large", "pages": []}
            raw = path.read_bytes()
        except OSError:
            return {"ok": False, "status": "unreadable_file", "pages": []}
        if not raw.startswith(b"%PDF-"):
            return {"ok": False, "status": "invalid_pdf", "pages": []}
        try:
            from pypdf import PdfReader
            import io
            reader = PdfReader(io.BytesIO(raw), strict=True)
            if reader.is_encrypted:
                return {"ok": False, "status": "encrypted_pdf", "pages": []}
            total = len(reader.pages)
            if total > self.max_pages:
                return {"ok": False, "status": "page_limit_exceeded", "page_count": total, "pages": []}
            pages, ocr_count = [], 0
            for index, page in enumerate(reader.pages, 1):
                try:
                    text = (page.extract_text() or "").strip()
                except Exception:
                    text = ""
                extraction = "embedded_text"
                if len(text) < _MIN_TEXT_CHARS:
                    if self.ocr_page is None:
                        pages.append({"page": index, "text": "", "status": "ocr_required", "citation": {"page": index}})
                        continue
                    try:
                        ocr_text = self.ocr_page(page, index)
                        if not isinstance(ocr_text, str):
                            pages.append({"page": index, "text": "", "status": "ocr_invalid_output",
                                          "citation": {"page": index}})
                            continue
                        text = ocr_text.strip()
                        extraction, ocr_count = "ocr", ocr_count + 1
                    except Exception:
                        pages.append({"page": index, "text": "", "status": "ocr_failed", "citation": {"page": index}})
                        continue
                text = text[:_MAX_PAGE_CHARS]
                pages.append({"page": index, "text": text,
                              "status": "extracted" if len(text) >= _MIN_TEXT_CHARS else "insufficient_text",
                              "extraction": extraction, "citation": {"page": index}})
            usable = sum(p["status"] == "extracted" for p in pages)
            return {"ok": True, "status": "ingested_not_verified" if usable else "no_extractable_text",
                    "source": {"title": (source_title.strip() if source_title is not None else path.stem)[:240],
                           "filename": path.name,
                           "subject": subject.strip() if subject is not None else None,
                           "sha256": _sha256(raw), "page_count": total},
                    "pages": pages, "extracted_page_count": usable, "ocr_page_count": ocr_count,
                    "warning": "Extraction and OCR do not verify factual accuracy, edition, or curriculum alignment."}
        except ImportError:
            return {"ok": False, "status": "pdf_dependency_unavailable", "pages": []}
        except Exception as exc:
            return {"ok": False, "status": "pdf_parse_failed", "error": type(exc).__name__, "pages": []}
