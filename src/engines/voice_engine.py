"""Reliable, content-addressed Edge-TTS narration with atomic cache writes."""
from __future__ import annotations

import asyncio
import hashlib
import os
import re
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path



class VoiceEngine:
    """Generate Bengali/English narration; expose failures instead of hiding them."""

    SYMBOLS = {
        "bengali": {
            "=": " সমান ", "+": " যোগ ", "−": " বিয়োগ ",
            "×": " গুণ ", "÷": " ভাগ ",
            "²": " বর্গ ", "³": " ঘন ", "√": " বর্গমূল ",
            "π": " পাই ", "∞": " অসীম ", "≠": " সমান নয় ",
            "≤": " ছোট অথবা সমান ", "≥": " বড় অথবা সমান ",
        },
        "english": {
            "=": " equals ", "+": " plus ", "−": " minus ",
            "×": " times ", "÷": " divided by ",
            "²": " squared ", "³": " cubed ", "√": " square root of ",
            "π": " pi ", "∞": " infinity ", "≠": " does not equal ",
            "≤": " less than or equal to ", "≥": " greater than or equal to ",
        },
    }
    PRONUNCIATION = {"বিয়োগ": "বিয়োগ"}

    def __init__(self, cache_dir="cache/audio", timeout=45):
        self.cache_dir = Path(cache_dir).expanduser()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = max(1, int(timeout))
        # Voice IDs and delivery controls can be tuned without code edits.
        self.voices = {
            "bengali": os.getenv("MINDLOOM_TTS_BENGALI_VOICE", "bn-BD-NabanitaNeural"),
            "english": os.getenv("MINDLOOM_TTS_ENGLISH_VOICE", "en-US-AriaNeural"),
        }
        self.rate = os.getenv("MINDLOOM_TTS_RATE", "+0%")
        self.pitch = os.getenv("MINDLOOM_TTS_PITCH", "+0Hz")
        self.volume = os.getenv("MINDLOOM_TTS_VOLUME", "+0%")
        self._local = threading.local()
        self.last_error = None
        self._guard = threading.Lock()
        self._key_locks = {}

    @property
    def last_error(self):
        """Return the last error for this caller, not another concurrent request."""
        return getattr(self._local, "last_error", None)

    @last_error.setter
    def last_error(self, value):
        self._local.last_error = value

    @staticmethod
    def detect_language(text: str, requested: str = "auto") -> str:
        """Choose a voice from the actual script, while respecting explicit language."""
        language = str(requested or "auto").strip().lower()
        if any(token in language for token in ("bn", "bengali", "বাংলা")):
            return "bengali"
        if any(token in language for token in ("en", "english")):
            return "english"
        bengali_chars = sum(1 for ch in str(text or "") if "\u0980" <= ch <= "\u09ff")
        latin_chars = sum(1 for ch in str(text or "") if "a" <= ch.lower() <= "z")
        return "bengali" if bengali_chars and bengali_chars >= latin_chars else "english"

    def prepare_text(self, text, lang="auto"):
        raw = str(text or "")
        spoken_language = self.detect_language(raw, lang)
        clean = raw.replace("\u00a0", " ").strip()
        clean = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", clean)
        clean = clean.replace("**", "").replace("__", "")
        clean = clean.replace(chr(96), "")
        clean = re.sub(r"(?m)^\s*[-•]\s+", "", clean)
        clean = re.sub(r"[ \t]+", " ", clean)
        clean = re.sub(r" *\n *", "\n", clean)
        for symbol, spoken in self.SYMBOLS[spoken_language].items():
            clean = clean.replace(symbol, spoken)
        for old, new in self.PRONUNCIATION.items():
            clean = clean.replace(old, new)
        clean = re.sub(r"[ \t]{2,}", " ", clean)
        clean = re.sub(r"([,;:!?।])\1+", r"\1", clean)
        clean = re.sub(r"\n{3,}", "\n\n", clean)
        clean = clean.strip()
        if clean and re.search(r"[\w\u0980-\u09ff]$", clean):
            clean += "।" if spoken_language == "bengali" else "."
        return clean

    @contextmanager
    def _key_lock(self, key):
        # Reference-count waiters as well as the active writer. Removing a lock
        # while another caller is waiting would allow duplicate cache writes.
        with self._guard:
            entry = self._key_locks.get(key)
            if entry is None:
                entry = {"lock": threading.Lock(), "users": 0}
                self._key_locks[key] = entry
            entry["users"] += 1
        try:
            with entry["lock"]:
                yield
        finally:
            with self._guard:
                entry["users"] -= 1
                if entry["users"] == 0 and self._key_locks.get(key) is entry:
                    del self._key_locks[key]

    def _generate(self, text, voice, destination):
        # Lazy import keeps the engine testable in minimal CI environments.
        import edge_tts

        async def save():
            communicator = edge_tts.Communicate(
                text=text, voice=voice, rate=self.rate, pitch=self.pitch, volume=self.volume
            )
            await communicator.save(str(destination))

        asyncio.run(save())

    def generate_voice(self, text: str, lang: str = "auto") -> Path | None:
        clean_lang = self.detect_language(str(text or ""), lang)
        clean_text = self.prepare_text(text, clean_lang)
        if not clean_text:
            self.last_error = "empty_text"
            return None
        voice = self.voices[clean_lang]
        identity = "\0".join((clean_text, voice, self.rate, self.pitch, self.volume, "edge-tts-v2"))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        target = self.cache_dir / (key + ".mp3")

        with self._key_lock(key):
            try:
                if target.is_file() and target.stat().st_size > 0:
                    self.last_error = None
                    return target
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
, clean):
            clean += "।" if spoken_language == "bengali" else "."
        return clean

    @contextmanager
    def _key_lock(self, key):
        # Reference-count waiters as well as the active writer. Removing a lock
        # while another caller is waiting would allow duplicate cache writes.
        with self._guard:
            entry = self._key_locks.get(key)
            if entry is None:
                entry = {"lock": threading.Lock(), "users": 0}
                self._key_locks[key] = entry
            entry["users"] += 1
        try:
            with entry["lock"]:
                yield
        finally:
            with self._guard:
                entry["users"] -= 1
                if entry["users"] == 0 and self._key_locks.get(key) is entry:
                    del self._key_locks[key]

    def _generate(self, text, voice, destination):
        # Lazy import keeps the engine testable in minimal CI environments.
        import edge_tts

        async def save():
            communicator = edge_tts.Communicate(
                text=text, voice=voice, rate=self.rate, pitch=self.pitch, volume=self.volume
            )
            await communicator.save(str(destination))

        asyncio.run(save())

    def generate_voice(self, text: str, lang: str = "auto") -> Path | None:
        clean_lang = self.detect_language(str(text or ""), lang)
        clean_text = self.prepare_text(text, clean_lang)
        if not clean_text:
            self.last_error = "empty_text"
            return None
        voice = self.voices[clean_lang]
        identity = "\0".join((clean_text, voice, self.rate, self.pitch, self.volume, "edge-tts-v2"))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        target = self.cache_dir / (key + ".mp3")

        with self._key_lock(key):
            try:
                if target.is_file() and target.stat().st_size > 0:
                    self.last_error = None
                    return target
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
