"""Strict, bounded validation for MindLoom's general-purpose typed response blocks."""
from __future__ import annotations

_ALLOWED = {"paragraph", "heading", "math", "table", "code", "bullet_list", "numbered_list", "warning"}
_MAX_BLOCKS = 30
_MAX_TEXT = 12000
_MAX_TOTAL_TEXT = 30000
_MAX_TABLE_CELLS = 600
_MAX_LIST_ITEMS = 30


def _text(value, *, limit: int, allow_empty: bool = False):
    """Accept text only; avoid rendering arbitrary objects via their repr()."""
    if not isinstance(value, str):
        return None
    clean = value.strip()
    if len(clean) > limit or (not allow_empty and not clean):
        return None
    return clean


def _cell(value):
    """Convert safe scalar table values to bounded display text."""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (str, int, float)):
        rendered = str(value)
        return rendered[:300] if len(rendered) <= 300 else None
    return None


def validate_response(payload: dict) -> dict:
    if not isinstance(payload, dict):
        return {"ok": False, "error": "Response must be a JSON object."}
    title = _text(payload.get("title", "MindLoom উত্তর"), limit=180)
    if title is None:
        return {"ok": False, "error": "Response title must be text within 180 characters."}
    blocks = payload.get("blocks")
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= _MAX_BLOCKS:
        return {"ok": False, "error": "Response must contain 1 to 30 content blocks."}

    clean = []
    total_text = len(title)
    table_cells = 0
    for block in blocks:
        if not isinstance(block, dict) or not isinstance(block.get("type"), str) or block.get("type") not in _ALLOWED:
            return {"ok": False, "error": "Unsupported response block."}
        kind = block["type"]
        if kind == "table":
            headers, rows = block.get("headers"), block.get("rows")
            if not isinstance(headers, list) or not 1 <= len(headers) <= 12:
                return {"ok": False, "error": "Invalid table headers."}
            if not isinstance(rows, list) or len(rows) > 50:
                return {"ok": False, "error": "Invalid table rows."}
            if any(not isinstance(row, list) or len(row) != len(headers) for row in rows):
                return {"ok": False, "error": "Table row width does not match headers."}
            table_cells += len(headers) + sum(len(row) for row in rows)
            if table_cells > _MAX_TABLE_CELLS:
                return {"ok": False, "error": "Response contains too many table cells."}
            header_text = [_cell(value) for value in headers]
            row_text = [[_cell(value) for value in row] for row in rows]
            if any(value is None for value in header_text) or any(
                value is None for row in row_text for value in row
            ):
                return {"ok": False, "error": "Table cells must be bounded scalar values."}
            total_text += sum(map(len, header_text)) + sum(len(value) for row in row_text for value in row)
            clean.append({"type": kind, "headers": header_text, "rows": row_text})
            continue
        if kind in {"bullet_list", "numbered_list"}:
            items = block.get("items")
            if not isinstance(items, list) or not 1 <= len(items) <= _MAX_LIST_ITEMS:
                return {"ok": False, "error": "List blocks need 1 to 30 items."}
            item_text = [_text(value, limit=500) for value in items]
            if any(value is None for value in item_text):
                return {"ok": False, "error": "List items must be non-empty text within 500 characters."}
            total_text += sum(map(len, item_text))
            clean.append({"type": kind, "items": item_text})
            continue

        content = _text(block.get("content"), limit=_MAX_TEXT)
        if content is None:
            return {"ok": False, "error": "Text block must be non-empty text within 12,000 characters."}
        total_text += len(content)
        item = {"type": kind, "content": content}
        if kind == "code":
            language = block.get("language", "text")
            if not isinstance(language, str):
                language = "text"
            language = language.lower()
            if not language.replace("-", "").replace("_", "").isalnum():
                language = "text"
            item["language"] = language[:30]
        clean.append(item)

        if total_text > _MAX_TOTAL_TEXT:
            return {"ok": False, "error": "Response exceeds the total text budget."}

    if total_text > _MAX_TOTAL_TEXT:
        return {"ok": False, "error": "Response exceeds the total text budget."}
    return {
        "ok": True,
        "title": title,
        "blocks": clean,
        "verification": "AI-generated; no independent factual verification is claimed.",
        "source_supported": payload.get("source_supported") is True,
    }
