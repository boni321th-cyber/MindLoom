import asyncio
import hashlib
import threading
from pathlib import Path

import edge_tts


class VoiceEngine:
    """Generate cached Edge-TTS narration without leaking event-loop state."""

    def __init__(self, cache_dir="cache/audio", timeout=30):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = max(1, float(timeout))
        self.voices = {
            "bengali": "bn-IN-TanishaaNeural",
            "english": "en-US-AriaNeural",
        }
        self.rate = "+0%"
        self.pitch = "+3Hz"
        self.volume = "+50%"
        self.last_error = None
        self._generation_lock = threading.Lock()

    SYMBOLS = {"=": " সমান ", "+": " যোগ ", "×": " গুণ ", "÷": " ভাগ ", "−": " বিয়োগ ", "²": " বর্গ "}
    PRONUNCIATION = {"বিয়োগ": "বিয়োগ"}

    def prepare_text(self, text):
        clean = str(text or "").strip()
        for symbol, word in self.SYMBOLS.items():
            clean = clean.replace(symbol, word)
        for old, new in self.PRONUNCIATION.items():
            clean = clean.replace(old, new)
        return clean

    async def _save(self, text, voice, destination):
        communicate = edge_tts.Communicate(
            text=text, voice=voice, rate=self.rate, pitch=self.pitch, volume=self.volume
        )
        await communicate.save(str(destination))

    def _sync_worker(self, text, voice, audio_path):
        temporary = Path(str(audio_path) + ".part")
        try:
            asyncio.run(asyncio.wait_for(self._save(text, voice, temporary), timeout=self.timeout))
            if not temporary.is_file() or temporary.stat().st_size == 0:
                raise RuntimeError("TTS returned an empty audio file")
            temporary.replace(audio_path)
            self.last_error = None
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

    def generate_voice(self, text: str, lang: str = "bengali"):
        if not isinstance(text, str):
            return None
        text = self.prepare_text(text)
        if not text or len(text) > 5000:
            return None

        clean_lang = "bengali" if any(
            token in str(lang or "").lower() for token in ("bn", "bengali", "বাংলা")
        ) else "english"
        voice = self.voices[clean_lang]
        digest = hashlib.sha256(
            f"{text}|{self.rate}|{self.pitch}|{self.volume}|{clean_lang}|{voice}".encode("utf-8")
        ).hexdigest()
        audio_path = self.cache_dir / f"{digest}.mp3"

        with self._generation_lock:
            try:
                if audio_path.is_file() and audio_path.stat().st_size > 0:
                    return audio_path
            except OSError:
                return None

            self.last_error = None
            worker = threading.Thread(
                target=self._sync_worker,
                args=(text, voice, audio_path),
                daemon=True,
                name="mindloom-edge-tts",
            )
            worker.start()
            worker.join(timeout=self.timeout + 1)
            if worker.is_alive():
                self.last_error = f"TimeoutError: TTS exceeded {self.timeout:g} seconds"
                return None
            try:
                if audio_path.is_file() and audio_path.stat().st_size > 0:
                    return audio_path
            except OSError:
                pass
            return None
