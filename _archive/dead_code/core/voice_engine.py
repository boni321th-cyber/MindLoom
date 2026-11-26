"""
MindLoom Voice Engine - Advanced Math Normalization
গাণিতিক চিহ্নকে স্বাভাবিক বাংলা কথায় রূপান্তর করে, যাতে ভয়েস বিকৃত না হয়।
"""

import asyncio
import hashlib
import re
from pathlib import Path
import edge_tts
from .config import AUDIO_CACHE_DIR, ensure_directories

class VoiceEngine:
    def __init__(self):
        ensure_directories()
        self.voice = "bn-BD-NabanitaNeural"
        self.rate = "-10%"  # একটু ধীরে, যাতে স্পষ্ট হয়
        self.pitch = "+0Hz"

    def _normalize_math_text(self, text: str) -> str:
        """গাণিতিক চিহ্নকে স্বাভাবিক বাংলা কথায় রূপান্তর করে"""
        # সংখ্যাগুলোকে বাংলায় রূপান্তর (ঐচ্ছিক, কিন্তু edge-tts ইংরেজি সংখ্যাও ভালো পড়ে)
        
        replacements = {
            "x²": "এক্সের বর্গ",
            "x³": "এক্সের ঘন",
            "x": "এক্স",
            "y": "ওয়াই",
            "=": " সমান ",
            "+": " প্লাস ",
            "-": " বিয়োগ ",
            "×": " গুণ ",
            "÷": " ভাগ ",
            "√": "বর্গমূল",
            "π": "পাই",
            ",": ", ",  # কমায় ভয়েস একটু থামে, যা টোন পরিবর্তনে সাহায্য করে
            ".": "। "   # পূর্ণচ্ছেদে ভয়েস থামে
        }
        
        result = text
        # দীর্ঘ শব্দগুলো আগে রিপ্লেস করতে হবে, নাহলে 'x' রিপ্লেস হলে 'x²' ঠিকমতো হবে না
        for old, new in sorted(replacements.items(), key=lambda item: len(item[0]), reverse=True):
            result = result.replace(old, new)
            
        # ডবল স্পেস রিমুভ
        result = re.sub(r'\s+', ' ', result).strip()
        if not result.endswith("।"):
            result += "।"
            
        return result

    def _get_cache_path(self, text: str) -> Path:
        raw = f"{self.voice}|{self.rate}|{self.pitch}|{text}"
        text_hash = hashlib.md5(raw.encode("utf-8")).hexdigest()
        return AUDIO_CACHE_DIR / f"{text_hash}.mp3"

    async def _generate_audio(self, text: str, output_path: Path):
        # নর্মালাইজড টেক্সট ব্যবহার করা হচ্ছে
        normalized_text = self._normalize_math_text(text)
        communicate = edge_tts.Communicate(
            text=normalized_text,
            voice=self.voice,
            rate=self.rate,
            pitch=self.pitch
        )
        await communicate.save(str(output_path))

    def generate_voice(self, text: str):
        if not text or not text.strip():
            return None

        output_path = self._get_cache_path(text)
        if output_path.exists():
            return output_path

        try:
            asyncio.run(self._generate_audio(text, output_path))
            return output_path
        except Exception as e:
            print(f"❌ ভয়েস এরর: {e}")
            return None