"""Generic lesson-step payload preparation shared by narration and handwriting UI.

This utility contains no subject knowledge, curriculum, chapter or topic content.
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any


def _contains_mpeg_audio_frame(data: bytes) -> bool:
    """Accept an ID3-prefixed or raw MPEG audio stream only when a full frame exists."""
    if not data:
        return False

    start = 0
    if data.startswith(b"ID3"):
        if len(data) < 10:
            return False
        size_bytes = data[6:10]
        if any(value & 0x80 for value in size_bytes):
            return False
        tag_size = (
            (size_bytes[0] << 21)
            | (size_bytes[1] << 14)
            | (size_bytes[2] << 7)
            | size_bytes[3]
        )
        start = 10 + tag_size
        if start > len(data):
            return False

    # Edge-TTS streams are MPEG audio. Scan a bounded prefix for a complete frame.
    end = min(len(data) - 3, start + 4096)
    for offset in range(start, end):
        header = int.from_bytes(data[offset : offset + 4], "big")
        if (header >> 21) & 0x7FF != 0x7FF:
            continue

        version = (header >> 19) & 0x3
        layer = (header >> 17) & 0x3
        bitrate_index = (header >> 12) & 0xF
        sample_index = (header >> 10) & 0x3
        padding = (header >> 9) & 0x1
        if version == 0x1 or layer == 0 or bitrate_index in (0, 0xF) or sample_index == 0x3:
            continue

        # Bitrate tables are in kbps; index zero and fifteen are invalid.
        if layer == 0x1:  # Layer III
            rates = (
                [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
                if version == 0x3
                else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0]
            )
        elif layer == 0x2:  # Layer II
            rates = [0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384, 0] if version == 0x3 else [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0]
        else:  # Layer I
            rates = [0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448, 0] if version == 0x3 else [0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256, 0]

        sample_rates = [44100, 48000, 32000]
        sample_rate = sample_rates[sample_index]
        if version == 0x2:
            sample_rate //= 2
        elif version == 0x0:
            sample_rate //= 4
        bitrate = rates[bitrate_index] * 1000
        coefficient = 12 if layer == 0x3 else (72 if layer == 0x1 and version != 0x3 else 144)
        frame_length = (coefficient * bitrate // sample_rate) + padding
        if frame_length >= 4 and offset + frame_length <= len(data):
            return True
    return False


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
        audio_bytes = audio_path.read_bytes()
    except OSError:
        return "", ""
    if not _contains_mpeg_audio_frame(audio_bytes):
        return "", ""
    return base64.b64encode(audio_bytes).decode("ascii"), "audio/mpeg"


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
