"""Validation for MindLoom's general-purpose, typed response blocks."""
from __future__ import annotations

_ALLOWED = {"paragraph", "heading", "math", "table", "code", "bullet_list", "numbered_list", "warning"}
_MAX_BLOCKS = 30
_MAX_TEXT = 12000


def validate_response(payload: dict) -> dict:
    if not isinstance(payload, dict):
        return {"ok": False, "error": "Response must be a JSON object."}
    title = str(payload.get("title") or "").strip()[:180]
    blocks = payload.get("blocks")
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= _MAX_BLOCKS:
        return {"ok": False, "error": "Response must contain 1 to 30 content blocks."}
    clean = []
    for block in blocks:
        if not isinstance(block, dict) or not isinstance(block.get("type"), str) or block.get("type") not in _ALLOWED:
            return {"ok": False, "error": "Unsupported response block."}
        kind = block["type"]
        if kind == "table":
            headers, rows = block.get("headers"), block.get("rows")
            if not isinstance(headers, list) or not headers or len(headers) > 12:
                return {"ok": False, "error": "Invalid table headers."}
            if not isinstance(rows, list) or len(rows) > 50:
                return {"ok": False, "error": "Invalid table rows."}
            if any(not isinstance(row, list) or len(row) != len(headers) for row in rows):
                return {"ok": False, "error": "Table row width does not match headers."}
            clean.append({
                "type": kind,
                "headers": [str(v)[:120] for v in headers],
                "rows": [[str(v)[:300] for v in row] for row in rows],
            })
            continue
        if kind in {"bullet_list", "numbered_list"}:
            items = block.get("items")
            if not isinstance(items, list) or not 1 <= len(items) <= 30:
                return {"ok": False, "error": "List blocks need 1 to 30 items."}
            clean.append({"type": kind, "items": [str(v)[:500] for v in items]})
            continue
        content = str(block.get("content") or "").strip()
        if not content or len(content) > _MAX_TEXT:
            return {"ok": False, "error": "Text block is empty or too long."}
        item = {"type": kind, "content": content}
        if kind == "code":
            language = str(block.get("language") or "text").lower()
            if not language.replace("-", "").replace("_", "").isalnum():
                language = "text"
            item["language"] = language[:30]
        clean.append(item)
    return {
        "ok": True,
        "title": title or "MindLoom উত্তর",
        "blocks": clean,
        "verification": "AI-generated; no independent factual verification is claimed.",
        "source_supported": bool(payload.get("source_supported")),
    }
