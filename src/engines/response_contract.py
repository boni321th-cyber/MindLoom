"""Validation for MindLoom's general-purpose, typed response blocks."""
from __future__ import annotations

_ALLOWED = {"paragraph", "heading", "math", "table", "code", "bullet_list", "numbered_list", "warning"}
_MAX_BLOCKS = 30
_MAX_TEXT = 12000
_MAX_TOTAL_CHARS = 30000
_MAX_TABLE_CELLS = 300


def _failure(message: str) -> dict:
    return {"ok": False, "error": message}


def _text(value, *, maximum: int, strip: bool = True):
    if not isinstance(value, str):
        raise ValueError("Expected text content.")
    clean = value.strip() if strip else value
    if not clean or len(clean) > maximum:
        raise ValueError("Text content is empty or too long.")
    return clean


def validate_response(payload: dict) -> dict:
    if not isinstance(payload, dict):
        return _failure("Response must be a JSON object.")
    raw_title = payload.get("title", "")
    if not isinstance(raw_title, str):
        return _failure("Response title must be text.")
    title = raw_title.strip()[:180]
    if "source_supported" in payload and not isinstance(payload["source_supported"], bool):
        return _failure("source_supported must be a boolean.")
    blocks = payload.get("blocks")
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= _MAX_BLOCKS:
        return _failure("Response must contain 1 to 30 content blocks.")

    clean = []
    total_chars = len(title)
    for block in blocks:
        if not isinstance(block, dict) or not isinstance(block.get("type"), str) or block.get("type") not in _ALLOWED:
            return _failure("Unsupported response block.")
        kind = block["type"]
        try:
            if kind == "table":
                headers, rows = block.get("headers"), block.get("rows")
                if not isinstance(headers, list) or not 1 <= len(headers) <= 12:
                    return _failure("Invalid table headers.")
                if not isinstance(rows, list) or len(rows) > 50 or len(rows) * len(headers) > _MAX_TABLE_CELLS:
                    return _failure("Invalid table rows or excessive table size.")
                clean_headers = [_text(value, maximum=120) for value in headers]
                total_chars += sum(map(len, clean_headers))
                clean_rows = []
                for row in rows:
                    if not isinstance(row, list) or len(row) != len(headers):
                        return _failure("Table row width does not match headers.")
                    clean_row = [_text(value, maximum=300) for value in row]
                    total_chars += sum(map(len, clean_row))
                    clean_rows.append(clean_row)
                if total_chars > _MAX_TOTAL_CHARS:
                    return _failure("Response exceeds the total text budget.")
                clean.append({"type": kind, "headers": clean_headers, "rows": clean_rows})
                continue

            if kind in {"bullet_list", "numbered_list"}:
                items = block.get("items")
                if not isinstance(items, list) or not 1 <= len(items) <= 30:
                    return _failure("List blocks need 1 to 30 items.")
                clean_items = [_text(value, maximum=500) for value in items]
                total_chars += sum(map(len, clean_items))
                if total_chars > _MAX_TOTAL_CHARS:
                    return _failure("Response exceeds the total text budget.")
                clean.append({
                    "type": kind,
                    "items": clean_items,
                })
                continue

            content = _text(block.get("content"), maximum=_MAX_TEXT)
            total_chars += len(content)
            if total_chars > _MAX_TOTAL_CHARS:
                return _failure("Response exceeds the total text budget.")
            item = {"type": kind, "content": content}
            if kind == "code":
                raw_language = block.get("language", "text")
                if not isinstance(raw_language, str):
                    return _failure("Code language must be text.")
                language = raw_language.strip().lower() or "text"
                if not language.replace("-", "").replace("_", "").isalnum():
                    language = "text"
                item["language"] = language[:30]
            clean.append(item)
        except ValueError:
            return _failure("Response contains a non-text or invalid content value.")

    return {
        "ok": True,
        "title": title or "MindLoom উত্তর",
        "blocks": clean,
        "verification": "AI-generated; no independent factual verification is claimed.",
        "source_supported": payload.get("source_supported", False),
    }
