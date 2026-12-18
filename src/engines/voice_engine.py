"""Reliable, content-addressed Edge-TTS narration with bounded coordination."""
from __future__ import annotations

import asyncio
import hashlib
import os
import re
import tempfile
import threading
from pathlib import Path


class VoiceEngine:
    """Generate Bengali/English narration with strict contracts and cache safety."""

    MAX_TEXT_CHARS = 12_000
    MAX_AUDIO_BYTES = 8 * 1024 * 1024
    SYMBOLS = {
        "bengali": {"=": " সমান ", "+": " যোগ ", "×": " গুণ ",
                    "÷": " ভাগ ", "−": " বিয়োগ ", "²": " বর্গ "},
        "english": {"=": " equals ", "+": " plus ", "×": " times ",
                    "÷": " divided by ", "−": " minus ", "²": " squared "},
    }
    PRONUNCIATION = {"বিয়োগ": "বিয়োগ"}

    def __init__(self, cache_dir="cache/audio", timeout=45):
        if isinstance(timeout, bool) or not isinstance(timeout, int):
            raise TypeError("timeout must be an integer number of seconds.")
        self.cache_dir = Path(cache_dir).expanduser()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = max(1, min(timeout, 300))
        # Prefer Bangladesh-locale voices for Bangladeshi learners.
        self.voices = {
            "bengali": os.getenv("MINDLOOM_BN_VOICE", "bn-BD-NabanitaNeural").strip(),
            "english": os.getenv("MINDLOOM_EN_VOICE", "en-US-AriaNeural").strip(),
        }
        self._allowed_voices = {
            "bengali": {"bn-BD-NabanitaNeural", "bn-BD-PradeepNeural",
                        "bn-IN-TanishaaNeural", "bn-IN-BashkarNeural"},
            "english": {"en-US-AriaNeural", "en-US-GuyNeural",
                        "en-US-JennyNeural", "en-GB-SoniaNeural", "en-GB-RyanNeural"},
        }
        if any(self.voices[language] not in allowed
               for language, allowed in self._allowed_voices.items()):
            raise ValueError("unsupported_configured_voice")
        # Neutral provider prosody avoids the artificial raised-pitch effect.
        self.rate, self.pitch, self.volume = "+0%", "+0Hz", "+0%"
        self._thread_state = threading.local()
        self.last_error = None
        self._guard = threading.Lock()
        # Entries count both the active caller and callers waiting for the same key.
        # They are removed as soon as the last caller leaves.
        self._key_locks: dict[str, tuple[threading.Lock, int]] = {}

    @property
    def last_error(self):
        # Errors belong to the requesting thread; concurrent requests must not
        # overwrite one another's status between generation and response handling.
        return getattr(self._thread_state, "last_error", None)

    @last_error.setter
    def last_error(self, value):
        self._thread_state.last_error = value

    def prepare_text(self, text: str, lang: str = "bengali") -> str:
        if not isinstance(text, str):
            raise ValueError("voice_text_must_be_text")
        language = self._normalise_language(lang)
        if len(text) > self.MAX_TEXT_CHARS:
            raise ValueError("voice_text_too_long")
        clean = text.replace("\r\n", "\n").replace("\r", "\n").strip()
        # Preserve punctuation and paragraph pauses; remove only unsafe controls.
        clean = "".join(char for char in clean if char in "\n\t" or ord(char) >= 32)
        clean = clean.replace("\t", " ")
        clean = re.sub(r" *\n *", "\n", clean)
        clean = re.sub(r"\n{3,}", "\n\n", clean)
        clean = re.sub(r" {2,}", " ", clean)
        for symbol, spoken in self.SYMBOLS[language].items():
            clean = clean.replace(symbol, spoken)
        if language == "bengali":
            for old, new in self.PRONUNCIATION.items():
                clean = clean.replace(old, new)
        if len(clean) > self.MAX_TEXT_CHARS:
            raise ValueError("normalized_voice_text_too_long")
        return clean

    @staticmethod
    def _normalise_language(lang: str | None) -> str:
        if lang is None:
            return "bengali"
        if not isinstance(lang, str):
            raise ValueError("voice_language_must_be_text")
        language = lang.strip().lower().replace("_", "-")
        if language in {"bengali", "bangla", "bn", "bn-bd", "bn-in", "বাংলা"}:
            return "bengali"
        if language in {"english", "en", "en-us", "en-gb"}:
            return "english"
        raise ValueError("unsupported_voice_language")

    def _acquire_key_lock(self, key: str) -> threading.Lock | None:
        with self._guard:
            entry = self._key_locks.get(key)
            if entry is None:
                lock, users = threading.Lock(), 0
            else:
                lock, users = entry
            self._key_locks[key] = (lock, users + 1)
        if lock.acquire(timeout=self.timeout):
            return lock
        # A prior provider worker may be stuck after its caller timed out.
        # Do not let another request wait forever behind that worker.
        with self._guard:
            entry = self._key_locks.get(key)
            if entry is not None and entry[0] is lock:
                remaining = entry[1] - 1
                if remaining <= 0:
                    self._key_locks.pop(key, None)
                else:
                    self._key_locks[key] = (lock, remaining)
        return None

    def _release_key_lock(self, key: str, lock: threading.Lock) -> None:
        lock.release()
        with self._guard:
            entry = self._key_locks.get(key)
            if entry is None or entry[0] is not lock:
                return
            remaining = entry[1] - 1
            if remaining <= 0:
                self._key_locks.pop(key, None)
            else:
                self._key_locks[key] = (lock, remaining)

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
        try:
            clean_lang = self._normalise_language(lang)
            clean_text = self.prepare_text(text, clean_lang)
        except ValueError as exc:
            self.last_error = str(exc)
            return None
        if not clean_text:
            self.last_error = "empty_text"
            return None

        voice = self.voices[clean_lang]
        identity = "\0".join((clean_text, voice, self.rate, self.pitch, self.volume, "edge-tts-v1"))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        target = self.cache_dir / (key + ".mp3")
        key_lock = self._acquire_key_lock(key)
        if key_lock is None:
            self.last_error = "voice_generation_busy_timeout"
            return None
        try:
            if target.is_symlink():
                # Never trust a cache entry that redirects reads outside this cache.
                target.unlink(missing_ok=True)
            if target.is_file():
                cached_size = target.stat().st_size
                if 0 < cached_size <= self.MAX_AUDIO_BYTES:
                    self.last_error = None
                    return target
                # Empty/corrupt or oversized cache entries are not reusable.
                target.unlink(missing_ok=True)
            fd, tmp_name = tempfile.mkstemp(prefix=key + ".", suffix=".part", dir=str(self.cache_dir))
            os.close(fd)
            temporary = Path(tmp_name)
            errors = []
            timed_out = threading.Event()
            handoff_guard = threading.Lock()
            worker_finished_before_timeout = threading.Event()
            lock_released = False

            def worker():
                try:
                    self._generate(clean_text, voice, temporary)
                except Exception as exc:
                    errors.append(exc)
                finally:
                    with handoff_guard:
                        release_from_worker = timed_out.is_set()
                        if not release_from_worker:
                            worker_finished_before_timeout.set()
                    if release_from_worker:
                        try:
                            temporary.unlink(missing_ok=True)
                        except OSError:
                            pass
                        self._release_key_lock(key, key_lock)

            thread = threading.Thread(target=worker, name="mindloom-edge-tts", daemon=True)
            thread.start()
            thread.join(self.timeout)
            if thread.is_alive():
                # Transfer lock ownership to the worker. A retry for the same
                # narration must not start a second provider request while the
                # timed-out request is still writing its temporary file.
                with handoff_guard:
                    timed_out.set()
                    release_in_request = worker_finished_before_timeout.is_set()
                if release_in_request:
                    try:
                        temporary.unlink(missing_ok=True)
                    except OSError:
                        pass
                    self._release_key_lock(key, key_lock)
                lock_released = True
                self.last_error = "voice_generation_timeout"
                return None
            if errors:
                self.last_error = f"{type(errors[0]).__name__}: {str(errors[0])[:240]}"
                return None
            if not temporary.is_file() or temporary.stat().st_size == 0:
                self.last_error = "voice_provider_returned_empty_audio"
                return None
            generated_size = temporary.stat().st_size
            if generated_size > self.MAX_AUDIO_BYTES:
                self.last_error = "voice_audio_too_large"
                return None
            os.replace(temporary, target)
            self.last_error = None
            return target
        except (OSError, RuntimeError, ValueError) as exc:
            self.last_error = f"{type(exc).__name__}: {str(exc)[:240]}"
            return None
        finally:
            if "thread" not in locals() or not thread.is_alive():
                try:
                    if "temporary" in locals():
                        temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            if "lock_released" not in locals() or not lock_released:
                self._release_key_lock(key, key_lock)
