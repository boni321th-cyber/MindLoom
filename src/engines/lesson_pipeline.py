"""Generic lesson-step payload preparation shared by narration and handwriting UI.

This utility contains no subject knowledge, curriculum, chapter or topic content.
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any


_MAX_AUDIO_BYTES = 8 * 1024 * 1024


def _voice_language(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("The voice language must be text.")
    language = value.strip().lower()
    if language in {"bengali", "bangla", "bn", "bn-bd", "বাংলা"}:
        return "bengali"
    if language in {"english", "en", "en-us", "en-gb", "ইংরেজি"}:
        return "english"
    raise ValueError("Voice language must be Bengali or English.")


def _audio_payload(text: str, voice_engine: Any, language: str = "bengali") -> tuple[str, str]:
    if not text.strip():
        return "", ""
    path = voice_engine.generate_voice(text, lang=language)
    if not path:
        return "", ""
    audio_path = Path(path)
    if audio_path.name == "test_output.mp3" or not audio_path.is_file():
        return "", ""
    try:
        # Do not read an unbounded provider/cache file into process memory.
        # Read at most one byte beyond the limit to detect oversized output
        # without trusting a prior stat() result.
        with audio_path.open("rb") as audio_file:
            audio_bytes = audio_file.read(_MAX_AUDIO_BYTES + 1)
        if not audio_bytes or len(audio_bytes) > _MAX_AUDIO_BYTES:
            return "", ""
        encoded = base64.b64encode(audio_bytes).decode("ascii")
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

    language = _voice_language(item.get("voice_language", item.get("language", "bengali")))
    audio, audio_mime = _audio_payload(say, voice_engine, language)
    result = {
        **item,
        "audio": audio,
        "audio_mime": audio_mime,
        "handwriting": {"text": text, "audio": audio},
    }
    if more is not None:
        more_language = _voice_language(more.get("voice_language", language))
        more_audio, more_mime = _audio_payload(more["say"], voice_engine, more_language)
        result["more"] = {**more, "audio": more_audio, "audio_mime": more_mime}
    return result
