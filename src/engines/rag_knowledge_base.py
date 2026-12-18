"""Persistent shared RAG store for all MindLoom subject engines.

The database starts empty. Uploaded material is parsed into provenance-bearing chunks,
but every chunk remains pending until an explicit human approval. SQLite FTS5 is used
when available; a deterministic lexical fallback keeps the store usable without it.
"""
from __future__ import annotations

import hashlib
import os
import re
import sqlite3
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from typing import Any

_TOKEN = re.compile(r"[\w\u0980-\u09ff]+", re.UNICODE)
DEFAULT_DB = Path(os.getenv("MINDLOOM_RAG_DB", "data/knowledge/mindloom_rag.sqlite3"))
CHUNK_CHARS = 1200
CHUNK_OVERLAP = 160
MAX_DOCUMENT_BYTES = 50 * 1024 * 1024
MAX_DOCUMENT_PAGES = 1000
MAX_EXTRACTED_TEXT_CHARS = 25000000
MAX_QUERY_CHARS = 4096
MAX_QUERY_TERMS = 64


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _tokens(value: str) -> list[str]:
    return [token.casefold() for token in _TOKEN.findall(str(value or "")) if len(token) > 1]


def split_into_chunks(text: str, size: int = CHUNK_CHARS,
                      overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split extracted text without creating curriculum or sample content."""
    if not isinstance(text, str):
        raise TypeError("Chunk input must be text.")
    if (isinstance(size, bool) or not isinstance(size, int)
            or isinstance(overlap, bool) or not isinstance(overlap, int)
            or size < 200 or overlap < 0 or overlap >= size):
        raise ValueError("Invalid chunk size/overlap.")
    clean = re.sub(r"[ \t]+", " ", text).strip()
    if not clean:
        return []
    chunks, start = [], 0
    while start < len(clean):
        end = min(len(clean), start + size)
        if end < len(clean):
            boundary = max(clean.rfind("\n", start, end),
                           clean.rfind("।", start, end),
                           clean.rfind(". ", start, end))
            if boundary > start + size // 2:
                end = boundary + 1
        piece = clean[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(clean):
            break
        start = max(start + 1, end - overlap)
    return chunks


def extract_document(filename: str, payload: bytes) -> tuple[list[dict[str, Any]], str]:
    """Extract bounded text from PDF, DOCX, TXT or Markdown with source locators."""
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("A document filename is required.")
    if not isinstance(payload, bytes):
        raise TypeError("Document payload must be bytes.")
    if len(payload) > MAX_DOCUMENT_BYTES:
        raise ValueError(f"The uploaded document exceeds the configured {MAX_DOCUMENT_BYTES}-byte limit.")
    if not payload:
        raise ValueError("The uploaded document is empty.")
    suffix = Path(filename).suffix.lower()
    pages: list[dict[str, Any]] = []
    extracted_chars = 0

    def add_page(locator: str, page_text: str, status: str | None = None) -> None:
        nonlocal extracted_chars
        if len(pages) >= MAX_DOCUMENT_PAGES:
            raise ValueError("The document exceeds the 1,000-page/section limit.")
        extracted_chars += len(page_text)
        if extracted_chars > MAX_EXTRACTED_TEXT_CHARS:
            raise ValueError("The extracted document exceeds the text-size limit.")
        record = {"locator": locator, "text": page_text}
        if status:
            record["status"] = status
        pages.append(record)

    if suffix == ".pdf":
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(payload), strict=False)
        if len(reader.pages) > MAX_DOCUMENT_PAGES:
            raise ValueError("The PDF exceeds the 1,000-page limit.")
        for number, page in enumerate(reader.pages, 1):
            page_text = (page.extract_text() or "").strip()
            add_page(f"page {number}", page_text,
                     "ocr_required" if not page_text else None)
    elif suffix in {".txt", ".md", ".markdown"}:
        text = payload.decode("utf-8-sig")
        add_page("document text", text)
    elif suffix == ".docx":
        import io
        import zipfile
        from docx import Document
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            expanded_size = sum(info.file_size for info in archive.infolist())
            if expanded_size > MAX_EXTRACTED_TEXT_CHARS * 4:
                raise ValueError("The DOCX expanded archive exceeds the safety limit.")
        document = Document(io.BytesIO(payload))
        for index, paragraph in enumerate(document.paragraphs, 1):
            paragraph_text = paragraph.text
            if paragraph_text.strip():
                add_page(f"paragraph {index}", paragraph_text)
    else:
        raise ValueError("Supported formats: PDF, DOCX, TXT and Markdown.")
    digest = hashlib.sha256(payload).hexdigest()
    return pages, digest


class RAGKnowledgeBase:
    """One durable knowledge store shared by every subject engine."""

    def __init__(self, database_path: str | Path | None = None):
        self.path = Path(database_path or DEFAULT_DB)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(str(self.path), timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=30000")
        return connection

    @contextmanager
    def _session(self):
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self):
        with self._lock, self._session() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    title TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    byte_size INTEGER NOT NULL,
                    uploaded_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending_review'
                );
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
                    subject TEXT NOT NULL,
                    locator TEXT NOT NULL,
                    ordinal INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    review_status TEXT NOT NULL DEFAULT 'pending',
                    reviewer TEXT,
                    rationale TEXT,
                    reviewed_at TEXT,
                    UNIQUE(document_id, locator, ordinal)
                );
                CREATE INDEX IF NOT EXISTS idx_chunks_subject_review
                    ON chunks(subject, review_status);
            """)
            try:
                db.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
                    USING fts5(chunk_id UNINDEXED, content, tokenize='unicode61')""")
                db.execute("""INSERT INTO chunks_fts(chunk_id, content)
                    SELECT c.chunk_id, c.content FROM chunks c
                    WHERE NOT EXISTS (SELECT 1 FROM chunks_fts f WHERE f.chunk_id=c.chunk_id)""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS chunks_fts_insert AFTER INSERT ON chunks
                    BEGIN INSERT INTO chunks_fts(chunk_id, content) VALUES (new.chunk_id, new.content); END""")
                db.execute("""CREATE TRIGGER IF NOT EXISTS chunks_fts_delete AFTER DELETE ON chunks
                    BEGIN DELETE FROM chunks_fts WHERE chunk_id=old.chunk_id; END""")
                self.fts_available = True
            except sqlite3.OperationalError:
                self.fts_available = False

    def ingest(self, filename: str, payload: bytes, subject: str = "general",
               title: str | None = None) -> dict[str, Any]:
        if subject is not None and not isinstance(subject, str):
            raise ValueError("Subject identifier must be text.")
        subject_key = (subject or "general").strip().lower().replace(" ", "_")
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", subject_key):
            raise ValueError("Invalid subject identifier.")
        if title is not None and not isinstance(title, str):
            raise ValueError("Document title must be text.")
        pages, digest = extract_document(filename, payload)
        document_id = digest
        title_value = (title if title is not None else Path(filename).stem).strip()[:240]
        if not title_value:
            raise ValueError("Document title must not be empty.")
        rows = []
        for page in pages:
            if page.get("status") == "ocr_required":
                continue
            for ordinal, chunk in enumerate(split_into_chunks(page["text"]), 1):
                chunk_digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
                chunk_id = hashlib.sha256(
                    f"{document_id}:{page['locator']}:{ordinal}:{chunk_digest}".encode()
                ).hexdigest()
                rows.append((chunk_id, page["locator"], ordinal, chunk, chunk_digest))
        with self._lock, self._session() as db:
            existing = db.execute("SELECT document_id FROM documents WHERE document_id=?",
                                  (document_id,)).fetchone()
            if existing:
                return {"ok": True, "duplicate": True, "document_id": document_id,
                        "chunks_added": 0, "status": "already_ingested"}
            db.execute("""INSERT INTO documents
                (document_id,filename,title,subject,sha256,byte_size,uploaded_at,status)
                VALUES (?,?,?,?,?,?,?,'pending_review')""",
                (document_id, Path(filename).name[:240], title_value, subject_key,
                 digest, len(payload), _now()))
            for chunk_id, locator, ordinal, content, chunk_digest in rows:
                db.execute("""INSERT INTO chunks
                    (chunk_id,document_id,subject,locator,ordinal,content,content_sha256)
                    VALUES (?,?,?,?,?,?,?)""",
                    (chunk_id, document_id, subject_key, locator, ordinal,
                     content, chunk_digest))
        return {"ok": True, "duplicate": False, "document_id": document_id,
                "filename": Path(filename).name, "subject": subject_key,
                "pages_extracted": sum(1 for p in pages if p.get("text")),
                "pages_needing_ocr": sum(1 for p in pages if p.get("status") == "ocr_required"),
                "chunks_added": len(rows), "status": "pending_review",
                "auto_approved": False, "sha256": digest}

    def pending_documents(self, limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int):
            return []
        limit = max(1, min(limit, 200))
        with self._session() as db:
            rows = db.execute("""SELECT d.document_id,d.filename,d.title,d.subject,d.sha256,
                d.uploaded_at,COUNT(c.chunk_id) AS chunk_count
                FROM documents d LEFT JOIN chunks c ON c.document_id=d.document_id
                WHERE d.status='pending_review' GROUP BY d.document_id
                ORDER BY d.uploaded_at DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(row) for row in rows]

    def pending_chunks(self, document_id: str, limit: int = 10) -> list[dict[str, Any]]:
        """Return a bounded preview so a reviewer can inspect content before approval."""
        if not isinstance(document_id, str) or not document_id.strip() or len(document_id) > 128:
            return []
        if isinstance(limit, bool) or not isinstance(limit, int):
            return []
        with self._session() as db:
            rows = db.execute("""SELECT chunk_id,locator,ordinal,content,content_sha256
                FROM chunks WHERE document_id=? AND review_status='pending'
                ORDER BY locator,ordinal LIMIT ?""",
                (document_id.strip(), max(1, min(limit, 25)))).fetchall()
        return [dict(row) for row in rows]

    def review_document(self, document_id: str, approved: bool, reviewer: str,
                        rationale: str) -> dict[str, Any]:
        # Do not let truthy strings/integers silently approve source material.
        if (not isinstance(document_id, str) or not document_id.strip()
                or len(document_id) > 128 or type(approved) is not bool
                or not isinstance(reviewer, str) or not isinstance(rationale, str)):
            raise ValueError("Invalid document review input.")
        document_id = document_id.strip()
        reviewer, rationale = reviewer.strip(), rationale.strip()
        if not reviewer or not rationale or len(reviewer) > 160 or len(rationale) > 1000:
            raise ValueError("Reviewer and rationale are required within their size limits.")
        status = "approved" if approved else "rejected"
        with self._lock, self._session() as db:
            result = db.execute("""UPDATE chunks SET review_status=?,reviewer=?,rationale=?,reviewed_at=?
                WHERE document_id=? AND review_status='pending'""",
                (status, reviewer, rationale, _now(), document_id))
            if result.rowcount == 0:
                exists = db.execute("SELECT 1 FROM documents WHERE document_id=?",
                                    (document_id,)).fetchone()
                if not exists:
                    return {"ok": False, "status": "document_not_found", "reviewed_chunks": 0}
                # A second decision must not relabel the document while its already
                # reviewed chunks retain the previous decision.
                return {"ok": False, "status": "no_pending_chunks", "reviewed_chunks": 0}
            db.execute("UPDATE documents SET status=? WHERE document_id=?",
                       (status, document_id))
        return {"ok": True, "status": status, "reviewed_chunks": result.rowcount}

    def retrieve(self, query: str, subject: str | None = None, limit: int = 8) -> dict[str, Any]:
        if not isinstance(query, str):
            return {"ok": False, "matches": [], "status": "invalid_query",
                    "error": "Query must be text."}
        if len(query) > MAX_QUERY_CHARS:
            return {"ok": False, "matches": [], "status": "query_too_long", "error": "Query exceeds 4,096 characters."}
        if subject is not None and not isinstance(subject, str):
            return {"ok": False, "matches": [], "status": "invalid_subject",
                    "error": "Subject identifier must be text."}
        if isinstance(limit, bool) or not isinstance(limit, int):
            return {"ok": False, "matches": [], "status": "invalid_limit",
                    "error": "Limit must be an integer."}
        limit = max(1, min(limit, 30))
        terms = _tokens(query)
        if not terms:
            return {"ok": True, "matches": [], "status": "empty_query"}
        terms = terms[:MAX_QUERY_TERMS]
        subject_key = (subject or "").strip().lower().replace(" ", "_")
        subject_key = {"math": "mathematics", "geo": "geography",
                       "computer_ict": "ict", "computer/ict": "ict"}.get(subject_key, subject_key)
        if subject_key and not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", subject_key):
            return {"ok": False, "matches": [], "status": "invalid_subject",
                    "error": "Subject identifier is not normalized or is too long."}
        clauses, params = ["c.review_status='approved'"], []
        if subject_key:
            clauses.append("(c.subject=? OR c.subject='general')")
            params.append(subject_key)
        where = " AND ".join(clauses)
        matches = []
        with self._session() as db:
            if self.fts_available:
                match_query = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
                try:
                    rows = db.execute(f"""SELECT c.*,d.title,d.filename,d.sha256 AS document_sha256,
                        bm25(chunks_fts) AS rank
                        FROM chunks_fts JOIN chunks c ON c.chunk_id=chunks_fts.chunk_id
                        JOIN documents d ON d.document_id=c.document_id
                        WHERE chunks_fts MATCH ? AND {where}
                        ORDER BY rank LIMIT ?""",
                        [match_query, *params, max(1, min(limit, 30))]).fetchall()
                    matches = [dict(row) for row in rows]
                except sqlite3.OperationalError:
                    matches = []
            if not matches:
                rows = db.execute(f"""SELECT c.*,d.title,d.filename,d.sha256 AS document_sha256
                    FROM chunks c JOIN documents d ON d.document_id=c.document_id
                    WHERE {where} ORDER BY c.rowid DESC LIMIT 5000""", params).fetchall()
                scored = []
                query_set = set(terms)
                for row in rows:
                    body_terms = set(_tokens(row["content"]))
                    overlap = len(query_set & body_terms)
                    if overlap:
                        scored.append((overlap / len(query_set), overlap, dict(row)))
                scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
                matches = [row for _, _, row in scored[:limit]]
        output = []
        for row in matches:
            output.append({
                "chunk_id": row["chunk_id"], "content": row["content"],
                "subject": row["subject"], "source": {
                    "title": row["title"], "filename": row["filename"],
                    "locator": row["locator"], "document_sha256": row["document_sha256"],
                },
                "review": {"status": row["review_status"], "reviewer": row["reviewer"],
                           "rationale": row["rationale"], "reviewed_at": row["reviewed_at"]},
                "retrieval_score": row.get("rank"),
            })
        return {"ok": True, "status": "evidence_found" if output else "no_approved_evidence",
                "matches": output, "match_count": len(output),
                "warning": None if output else
                "No approved uploaded-document evidence matched. Do not fabricate citations or textbook claims.",
                "retrieval_method": "sqlite_fts5" if self.fts_available else "lexical_fallback"}

    def stats(self) -> dict[str, Any]:
        with self._session() as db:
            docs = db.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunks = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            statuses = {row[0]: row[1] for row in db.execute(
                "SELECT review_status,COUNT(*) FROM chunks GROUP BY review_status").fetchall()}
        return {"documents": docs, "chunks": chunks,
                "pending_chunks": statuses.get("pending", 0),
                "approved_chunks": statuses.get("approved", 0),
                "rejected_chunks": statuses.get("rejected", 0),
                "retrieval": "sqlite_fts5" if self.fts_available else "lexical_fallback"}
