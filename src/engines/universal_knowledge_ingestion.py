"""Universal, provenance-preserving ingestion for local Markdown/text knowledge."""
from __future__ import annotations
import hashlib
import heapq
import re
from pathlib import Path
from typing import Any

_ALLOWED_SUFFIXES = {".md", ".txt"}
_MAX_FILE_BYTES = 2_000_000
_MAX_CHUNK_CHARS = 2400
_MIN_CHUNK_CHARS = 80
_TOKEN_RE = re.compile(r"[\w\u0980-\u09ff]+", re.UNICODE)
_FRONT_KEY = re.compile(r"^([a-zA-Z][a-zA-Z0-9_-]*):\s*(.*?)\s*$")

_MAX_SEARCH_FILES = 500
_MAX_SEARCH_ENTRIES = 2_000
_MAX_SEARCH_BYTES = 25_000_000
_MAX_SEARCH_QUERY_CHARS = 4096

def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _tokens(text: str) -> set[str]:
    return {t.casefold() for t in _TOKEN_RE.findall(str(text or "")) if len(t) > 1}

def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.lower() in {"null", "none", "~"}:
        return None
    if value.startswith("[") and value.endswith("]"):
        return [part.strip().strip("'").strip('"') for part in value[1:-1].split(",") if part.strip()]
    return value

def parse_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    marker = text.find("\n---", 4)
    if marker < 0:
        return {}, text
    metadata = {}
    for line in text[4:marker].splitlines():
        match = _FRONT_KEY.match(line)
        if match:
            metadata[match.group(1).lower().replace("-", "_")] = _parse_scalar(match.group(2))
    body = text[marker + 4:]
    return metadata, body[1:] if body.startswith("\n") else body

def _review_state(metadata: dict) -> str:
    reviewer = str(metadata.get("reviewed_by") or "").strip()
    reviewed_on = str(metadata.get("reviewed_on") or "").strip()
    explicit = metadata.get("teacher_verified") is True
    pending = any(x.lower() in {"pending", "unknown", "todo"} for x in (reviewer, reviewed_on))
    return "teacher_reviewed_metadata_present" if explicit and reviewer and reviewed_on and not pending else "not_teacher_verified"

def _split_sections(body: str) -> list[tuple[str, str]]:
    sections = []
    heading, current = "Document", []
    for line in body.splitlines():
        if line.lstrip().startswith("#"):
            if current:
                sections.append((heading, current))
            heading, current = line.lstrip("# ").strip()[:180] or "Section", []
        else:
            current.append(line)
    if current:
        sections.append((heading, current))
    if not sections and body.strip():
        sections = [(heading, body.splitlines())]
    chunks = []
    for title, lines in sections:
        paragraph = []
        for line in lines + [""]:
            if not line.strip():
                if paragraph:
                    chunks.append((title, "\n".join(paragraph).strip()))
                    paragraph = []
            else:
                paragraph.append(line.rstrip())
    bounded = []
    for title, content in chunks:
        for offset in range(0, len(content), _MAX_CHUNK_CHARS):
            piece = content[offset:offset + _MAX_CHUNK_CHARS]
            if len(piece.strip()) >= _MIN_CHUNK_CHARS:
                bounded.append((title, piece))
    return bounded

class UniversalKnowledgeIngestion:
    """Index local notes; never certify factual truth."""
    def __init__(self, knowledge_dir: str | Path | None = None):
        self.root = (Path(knowledge_dir) if knowledge_dir else Path(__file__).resolve().parents[2] / "knowledge").resolve()

    def ingest_file(self, relative_path: str) -> dict:
        try:
            requested = Path(relative_path)
            if requested.is_absolute():
                raise ValueError("absolute paths are not accepted")
            lexical = self.root / requested
            # Reject symlinks in every requested path component before resolving.
            cursor = self.root
            for part in requested.parts:
                if part in {"", ".", ".."}:
                    if part == "..":
                        raise ValueError("parent traversal is not accepted")
                    continue
                cursor = cursor / part
                if cursor.is_symlink():
                    raise ValueError("symlink paths are not accepted")
            candidate = lexical.resolve(strict=True)
            candidate.relative_to(self.root)
        except (OSError, ValueError, TypeError):
            return {"ok": False, "status": "invalid_or_missing_path", "chunks": []}
        if not candidate.is_file() or candidate.suffix.lower() not in _ALLOWED_SUFFIXES:
            return {"ok": False, "status": "unsupported_file", "chunks": []}
        try:
            if candidate.stat().st_size > _MAX_FILE_BYTES:
                return {"ok": False, "status": "file_too_large", "chunks": []}
            raw = candidate.read_bytes()
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeError):
            return {"ok": False, "status": "unreadable_file", "chunks": []}
        metadata, body = parse_front_matter(text)
        if not body.strip():
            return {"ok": False, "status": "empty_document", "chunks": []}
        relative = candidate.relative_to(self.root).as_posix()
        digest = _digest(raw)
        chunks = []
        for index, (heading, content) in enumerate(_split_sections(body), 1):
            chunk_id = hashlib.sha256(f"{digest}:{index}:{heading}".encode()).hexdigest()[:24]
            chunks.append({
                "chunk_id": chunk_id, "index": index, "heading": heading, "content": content,
                "sha256": hashlib.sha256(content.encode()).hexdigest(),
                "source": {
                    "path": relative, "sha256": digest, "subject": relative.split("/", 1)[0],
                    "title": str(metadata.get("source_title") or metadata.get("title") or candidate.stem)[:240],
                    "publisher": metadata.get("source_publisher"), "edition": metadata.get("source_edition"),
                    "source_url": metadata.get("source_url"), "source_pages": metadata.get("source_pages"),
                    "status": str(metadata.get("status") or "unspecified"),
                    "review_state": _review_state(metadata), "reviewed_by": metadata.get("reviewed_by"),
                    "reviewed_on": metadata.get("reviewed_on"),
                },
            })
        if not chunks:
            return {"ok": False, "status": "no_indexable_text", "chunks": [], "source_sha256": digest}
        return {
            "ok": True, "status": "ingested_not_verified", "source_sha256": digest,
            "source_path": relative, "metadata": metadata, "review_state": _review_state(metadata),
            "chunk_count": len(chunks), "chunks": chunks,
            "warning": "Ingestion, hashing and metadata do not prove factual correctness or teacher approval.",
        }

    def search(self, query: str, subject: str | None = None, limit: int = 5) -> dict:
        if not isinstance(query, str):
            return {"ok": False, "status": "invalid_query", "results": []}
        if len(query) > _MAX_SEARCH_QUERY_CHARS:
            return {"ok": False, "status": "query_too_long", "results": []}
        if subject is not None and (not isinstance(subject, str) or
                (subject and not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", subject))):
            return {"ok": False, "status": "invalid_subject", "results": []}
        if isinstance(limit, bool) or not isinstance(limit, int):
            return {"ok": False, "status": "invalid_limit", "results": []}
        cap = max(1, min(limit, 20))
        terms = _tokens(query)
        if not terms:
            return {"ok": True, "status": "empty_query", "results": []}
        try:
            folders = [self.root / subject] if subject else sorted(
                p for p in self.root.iterdir() if p.is_dir() and not p.is_symlink()
            )
        except OSError:
            return {"ok": True, "status": "no_knowledge_root", "results": []}
        ranked: list[tuple[float, str, int, dict]] = []
        scanned_files = scanned_bytes = examined_entries = 0
        truncated = False
        for folder in folders:
            try:
                folder.resolve().relative_to(self.root)
            except (OSError, ValueError):
                continue
            if not folder.is_dir() or folder.is_symlink():
                continue
            for path in folder.rglob("*"):
                examined_entries += 1
                if examined_entries > _MAX_SEARCH_ENTRIES:
                    truncated = True
                    break
                if path.is_symlink() or path.suffix.lower() not in _ALLOWED_SUFFIXES:
                    continue
                if scanned_files >= _MAX_SEARCH_FILES:
                    truncated = True
                    break
                try:
                    file_size = path.stat().st_size
                except OSError:
                    continue
                if file_size > _MAX_FILE_BYTES or scanned_bytes + file_size > _MAX_SEARCH_BYTES:
                    truncated = True
                    continue
                scanned_files += 1
                scanned_bytes += file_size
                ingested = self.ingest_file(path.relative_to(self.root).as_posix())
                for chunk in ingested.get("chunks", []):
                    haystack = _tokens(chunk["heading"] + " " + chunk["content"])
                    score = len(terms & haystack) / len(terms)
                    if score:
                        item = {"score": round(score, 4), "chunk": chunk,
                                "retrieval_status": "lexical_candidate_not_semantic_verification"}
                        key = (score, chunk["source"]["path"], chunk["index"], item)
                        if len(ranked) < cap:
                            heapq.heappush(ranked, key)
                        elif key[:3] > ranked[0][:3]:
                            heapq.heapreplace(ranked, key)
            if scanned_files >= _MAX_SEARCH_FILES:
                truncated = True
                break
        results = [item for _, _, _, item in sorted(
            ranked, key=lambda row: (-row[0], row[1], row[2])
        )]
        return {"ok": True, "status": "candidates_found" if results else "no_matching_chunks",
                "results": results, "files_scanned": scanned_files,
                "bytes_scanned": scanned_bytes, "entries_examined": min(examined_entries, _MAX_SEARCH_ENTRIES), "scan_truncated": truncated,
                "warning": "Lexical retrieval ranks candidates; it does not establish relevance, entailment or truth."}
