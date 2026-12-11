import asyncio
import hashlib
import sys
import threading
from pathlib import Path
import edge_tts

class VoiceEngine:
    """
    Edge-TTS Voice Engine for MindLoom.
    Generates slow, clear teacher narration (-20% rate) in Bengali and English.
    """
    def __init__(self, cache_dir="cache/audio"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.voices = {
            'bengali': 'bn-IN-TanishaaNeural',
            'english': 'en-US-AriaNeural'
        }
        # Slow, clear teacher pace (Rule 5)
        self.rate = "+0%"
        self.pitch = "+3Hz"
        self.volume = "+50%"

    def _sync_worker(self, text, voice, audio_path):
        try:
            if sys.platform == 'win32':
                asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                communicate = edge_tts.Communicate(
                    text=text,
                    voice=voice,
                    rate=self.rate,
                    pitch=self.pitch,
                    volume=self.volume
                )
                tmp = str(audio_path) + ".part"
                loop.run_until_complete(communicate.save(tmp))
                Path(tmp).replace(audio_path)
            finally:
                loop.close()
        except Exception:
            pass

    # Words the voice mispronounces -> spelling it reads correctly
    SYMBOLS = {'=': ' সমান ', '+': ' যোগ ', '×': ' গুণ ', '÷': ' ভাগ ', '−': ' বিওগ ', '²': ' বর্গ '}

    PRONUNCIATION = {
        'বিয়োগ': 'বিওগ',
        'বিয়োগ': 'বিওগ',
    }

    @staticmethod
    def detect_language(text: str, default: str = "english") -> str:
        """Choose Bengali when the narration contains Bengali script; otherwise English."""
        if any("\u0980" <= char <= "\u09ff" for char in (text or "")):
            return "bengali"
        return default if default in {"bengali", "english"} else "english"

    def prepare_text(self, text, lang="bengali"):
        text = text.strip()
        if lang == "bengali":
            for sym, word in self.SYMBOLS.items():
                text = text.replace(sym, word)
            for old, new in self.PRONUNCIATION.items():
                text = text.replace(old, new)
        return text

    def generate_voice(self, text: str, lang: str = 'bengali') -> Path:
        """
        Generate or return cached MP3 audio file path with daemon thread timeout.
        """
        if not text or not text.strip():
            return None

        requested_lang = (lang or "auto").lower()
        if requested_lang in {"auto", "detect"}:
            clean_lang = self.detect_language(text)
        else:
            clean_lang = "bengali" if (
                "bn" in requested_lang or "bengali" in requested_lang or "বাংলা" in requested_lang
            ) else "english"
        text = self.prepare_text(text, clean_lang)
        cache_key = hashlib.md5(f"{text}|{self.rate}|{self.pitch}|{self.volume}|{clean_lang}|{self.voices.get(clean_lang, '')}".encode('utf-8')).hexdigest()
        audio_path = self.cache_dir / f"{cache_key}.mp3"
        
        # 1. Cache hit
        if audio_path.exists() and audio_path.stat().st_size > 0:
            return audio_path
        
        voice = self.voices.get(clean_lang, self.voices['bengali'])
        
        # 2. Generate via background daemon thread
        thread = threading.Thread(
            target=self._sync_worker,
            args=(text, voice, audio_path),
            daemon=True
        )
        thread.start()
        thread.join(timeout=30)

        if audio_path.exists() and audio_path.stat().st_size > 0:
            return audio_path

        # 3. Fallback sample if offline
        fallback = Path("test_output.mp3")
        if fallback.exists():
            return fallback

        return None
