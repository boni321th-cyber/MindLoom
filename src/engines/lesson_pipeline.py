"""Prepare narration and handwriting payloads for the shared lesson player."""

import base64
from pathlib import Path

from src.engines.handwriting_engine import HandwritingEngine


MAX_AUDIO_BYTES = 10_000_000


def _audio_payload(path):
    if not path:
        return ""
    try:
        audio_path = Path(path)
        if audio_path.name == "test_output.mp3" or not audio_path.is_file():
            return ""
        if audio_path.stat().st_size <= 0 or audio_path.stat().st_size > MAX_AUDIO_BYTES:
            return ""
        return base64.b64encode(audio_path.read_bytes()).decode("ascii")
    except (OSError, TypeError, ValueError):
        return ""


def prepare_lesson_step(item, voice_engine, language="bengali"):
    """Attach one narration and its handwriting text to a lesson step."""
    if not isinstance(item, dict):
        raise ValueError("lesson step must be an object")
    say = item.get("say", "")
    text = item.get("text", "")
    if not isinstance(say, str) or not isinstance(text, str):
        raise ValueError("lesson narration and text must be strings")

    audio_b64 = _audio_payload(voice_engine.generate_voice(say, lang=language)) if say else ""
    handwriting = HandwritingEngine.prepare_step(text, audio_b64)

    more = item.get("more")
    if more is not None:
        if not isinstance(more, dict):
            raise ValueError("more explanation must be an object")
        more_say = more.get("say", "")
        if not isinstance(more_say, str):
            raise ValueError("more explanation narration must be a string")
        more_audio = _audio_payload(voice_engine.generate_voice(more_say, lang=language)) if more_say else ""
        more = {
            **more,
            "audio": more_audio,
            "audio_mime": "audio/mpeg" if more_audio else "",
        }

    return {
        **item,
        "audio": audio_b64,
        "audio_mime": "audio/mpeg" if audio_b64 else "",
        "handwriting": handwriting,
        "more": more,
    }
