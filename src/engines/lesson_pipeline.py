"""Generic lesson-step payload preparation shared by narration and handwriting UI.

This utility contains no subject knowledge, curriculum, chapter or topic content.
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any


def _audio_payload(text: str, voice_engine: Any) -> tuple[str, str]:
    if not text.strip():
        return "", ""
    path = voice_engine.generate_voice(text, lang="bengali")
    if not path:
        return "", ""
    audio_path = Path(path)
    if audio_path.name == "test_output.mp3" or not audio_path.is_file():
        return "", ""
    try:
        encoded = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    except OSError:
        return "", ""
    return encoded, "audio/mpeg"


def prepare_lesson_step(item: dict[str, Any], voice_engine: Any) -> dict[str, Any]:
    """Prepare one validated step and keep handwriting synchronized with its audio."""
    if not isinstance(item, dict):
        raise ValueError("A lesson step must be an object.")
    say = item.get("say")
    text = item.get("text")
    if not isinstance(say, str) or not say.strip():
        raise ValueError("A lesson step requires non-empty spoken text.")
    if not isinstance(text, str):
        raise ValueError("A lesson step requires text for the board.")
    more = item.get("more")
    if more is not None:
        if not isinstance(more, dict):
            raise ValueError("The more explanation payload must be an object.")
        if not isinstance(more.get("say"), str) or not more["say"].strip():
            raise ValueError("The more explanation requires spoken text.")
        if "lines" in more and not isinstance(more["lines"], list):
            raise ValueError("More explanation lines must be a list.")

    audio, audio_mime = _audio_payload(say, voice_engine)
    result = {
        **item,
        "audio": audio,
        "audio_mime": audio_mime,
        "handwriting": {"text": text, "audio": audio},
    }
    if more is not None:
        more_audio, more_mime = _audio_payload(more["say"], voice_engine)
        result["more"] = {**more, "audio": more_audio, "audio_mime": more_mime}
    return result
