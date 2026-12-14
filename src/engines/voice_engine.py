"""Reliable, content-addressed Edge-TTS narration with atomic cache writes."""
from __future__ import annotations

import asyncio
import hashlib
import os
import tempfile
import threading
from pathlib import Path

from src.engines.lesson_pipeline import _contains_mpeg_audio_frame


class VoiceEngine:
    """Generate Bengali/English narration; expose failures instead of hiding them."""

    SYMBOLS = {"=": " সমান ", "+": " যোগ ", "×": " গুণ ", "÷": " ভাগ ", "−": " বিয়োগ ", "²": " বর্গ "}
    PRONUNCIATION = {"বিয়োগ": "বিয়োগ", "বিয়োগ": "বিয়োগ"}

    def __init__(self, cache_dir="cache/audio", timeout=45):
        self.cache_dir = Path(cache_dir).expanduser()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = max(1, int(timeout))
        self.voices = {"bengali": "bn-IN-TanishaaNeural", "english": "en-US-AriaNeural"}
        self.rate, self.pitch, self.volume = "-12%", "+0Hz", "+0%"
        self.last_error = None
        self._guard = threading.Lock()
        self._key_locks = {}

    def prepare_text(self, text):
        clean = str(text or "").strip()
        for symbol, spoken in self.SYMBOLS.items():
            clean = clean.replace(symbol, spoken)
        for old, new in self.PRONUNCIATION.items():
            clean = clean.replace(old, new)
        return clean

    def _lock_for(self, key):
        with self._guard:
            lock = self._key_locks.get(key)
            if lock is None:
                lock = threading.Lock()
                self._key_locks[key] = lock
            return lock

    def _generate(self, text, voice, destination):
        # Lazy import keeps the engine testable in minimal CI environments.
        import edge_tts

        async def save():
            communicator = edge_tts.Communicate(
                text=text, voice=voice, rate=self.rate, pitch=self.pitch, volume=self.volume
            )
            await communicator.save(str(destination))

        asyncio.run(save())

    def generate_voice(self, text: str, lang: str = "bengali") -> Path | None:
        clean_text = self.prepare_text(text)
        if not clean_text:
            self.last_error = "empty_text"
            return None
        language = str(lang or "bengali").strip().lower()
        clean_lang = "bengali" if any(x in language for x in ("bn", "bengali", "বাংলা")) else "english"
        voice = self.voices[clean_lang]
        identity = "\0".join((clean_text, voice, self.rate, self.pitch, self.volume, "edge-tts-v1"))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        target = self.cache_dir / (key + ".mp3")

        with self._lock_for(key):
            try:
                if target.is_file():
                    try:
                        cached_audio = target.read_bytes()
                    except OSError:
                        cached_audio = b""
                    if _contains_mpeg_audio_frame(cached_audio):
                        self.last_error = None
                        return target
                    # Never serve a corrupt/legacy cache entry as an MP3 response.
                    target.unlink(missing_ok=True)
                fd, tmp_name = tempfile.mkstemp(prefix=key + ".", suffix=".part", dir=str(self.cache_dir))
                os.close(fd)
                temporary = Path(tmp_name)
                errors = []
                timed_out = threading.Event()

                def worker():
                    try:
                        self._generate(clean_text, voice, temporary)
                    except Exception as exc:
                        errors.append(exc)
                    finally:
                        if timed_out.is_set():
                            try:
                                temporary.unlink(missing_ok=True)
                            except OSError:
                                pass

                thread = threading.Thread(target=worker, name="mindloom-edge-tts", daemon=True)
                thread.start()
                thread.join(self.timeout)
                if thread.is_alive():
                    timed_out.set()
                    self.last_error = "voice_generation_timeout"
                    return None
                if errors:
                    self.last_error = f"{type(errors[0]).__name__}: {str(errors[0])[:240]}"
                    return None
                if not temporary.is_file() or temporary.stat().st_size == 0:
                    self.last_error = "voice_provider_returned_empty_audio"
                    return None
                try:
                    generated_audio = temporary.read_bytes()
                except OSError:
                    self.last_error = "voice_provider_audio_unreadable"
                    return None
                if not _contains_mpeg_audio_frame(generated_audio):
                    self.last_error = "voice_provider_returned_invalid_mpeg_audio"
                    return None
                os.replace(temporary, target)
                self.last_error = None
                return target
            except (OSError, RuntimeError, ValueError) as exc:
                self.last_error = f"{type(exc).__name__}: {str(exc)[:240]}"
                return None
            finally:
                # A timed-out worker may still be writing; it owns cleanup in that case.
                if "thread" not in locals() or not thread.is_alive():
                    try:
                        if "temporary" in locals():
                            temporary.unlink(missing_ok=True)
                    except OSError:
                        pass
