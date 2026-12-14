"""Deterministic quality checks for lessons produced by the shared Global AI Engine.

These checks validate presentation and lesson structure. They do not pretend to
prove scientific or mathematical facts; factual grounding remains a separate gate.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any


_TERMINAL_SENTENCE = re.compile(r"(?:[!?।]+|(?<!\d)\.(?=\s|$))")


def _sentence_count(text: str) -> int:
    """Count sentence endings without treating decimal points as sentence breaks."""
    count = len(_TERMINAL_SENTENCE.findall(text))
    return count or (1 if text.strip() else 0)


def validate_lesson_quality(
    lesson: dict[str, Any],
    *,
    intent: str = "explain",
    level: str = "beginner",
    voice_lang: str = "Bengali",
) -> list[str]:
    """Return blocking structural/presentation issues; an empty list means pass."""
    issues: list[str] = []
    if not isinstance(lesson, dict):
        return ["lesson must be an object"]

    title = str(lesson.get("title") or "").strip()
    if not title:
        issues.append("lesson title is empty")
    elif len(title) > 180:
        issues.append("lesson title is too long")

    steps = lesson.get("steps")
    if not isinstance(steps, list) or not 3 <= len(steps) <= 14:
        return issues + ["lesson must contain between 3 and 14 steps"]

    bengali_requested = "bengali" in voice_lang.lower() or "বাংলা" in voice_lang.lower()
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            issues.append(f"step {index} is not an object")
            continue

        say = str(step.get("say") or "").strip()
        if not say:
            issues.append(f"step {index} has no spoken explanation")
        elif len(say) > 700:
            issues.append(f"step {index} spoken explanation is too long")
        elif _sentence_count(say) > 2:
            issues.append(f"step {index} has more than two spoken sentences")

        if say and bengali_requested:
            letters = [c for c in say if unicodedata.category(c).startswith("L")]
            bengali_letters = [c for c in letters if "\u0980" <= c <= "\u09ff"]
            if letters and len(bengali_letters) / len(letters) < 0.35:
                issues.append(f"step {index} is not written primarily in Bengali script")

        draw = step.get("draw")
        if not isinstance(draw, dict):
            issues.append(f"step {index} has no board object")
            continue
        draw_type = str(draw.get("type") or "text").lower()
        board = str(draw.get("content") or "").strip()
        if not board:
            issues.append(f"step {index} has empty board content")
        if len(board) > 1200:
            issues.append(f"step {index} board content is too long")
        if draw_type == "text" and len(board.splitlines()) > 4:
            issues.append(f"step {index} uses more than four board lines")
        if say and board and " ".join(say.casefold().split()) == " ".join(board.casefold().split()):
            issues.append(f"step {index} repeats the spoken explanation verbatim on the board")
        if draw_type == "diagram":
            spec = draw.get("diagram")
            if not isinstance(spec, dict):
                issues.append(f"step {index} diagram specification is missing")
            else:
                nodes, edges = spec.get("nodes"), spec.get("edges")
                if not isinstance(nodes, list) or not 2 <= len(nodes) <= 8:
                    issues.append(f"step {index} diagram must contain 2 to 8 nodes")
                elif not isinstance(edges, list) or not edges:
                    issues.append(f"step {index} diagram has no connections")
        if draw_type == "graph":
            expression = draw.get("expression")
            if not isinstance(expression, str) or not expression.strip():
                issues.append(f"step {index} graph expression is missing")

    # The level is intentionally accepted as context for future calibrated checks.
    # Do not impose a fixed step count on solve/translate/summarize tasks.
    _ = intent, level
    return issues
