import os
from pathlib import Path

# প্রজেক্টের মূল ডিরেক্টরি (D:\MindLoom)
BASE_DIR = Path(__file__).resolve().parents[2]

# ডেটা এবং অ্যাসেট ফোল্ডারের পাথ
DATA_DIR = BASE_DIR / "data"
LESSONS_DIR = DATA_DIR / "lessons"
GENERATED_DIR = DATA_DIR / "generated"

ASSETS_DIR = BASE_DIR / "assets"
AUDIO_CACHE_DIR = ASSETS_DIR / "audio_cache"
TEMP_DIR = ASSETS_DIR / "temp"

EXPORTS_DIR = BASE_DIR / "exports"
REPORTS_DIR = BASE_DIR / "reports"

# ফোল্ডারগুলো না থাকলে অটোমেটিক তৈরি করে নেওয়ার ফাংশন
def ensure_directories():
    for directory in [DATA_DIR, LESSONS_DIR, GENERATED_DIR, ASSETS_DIR, AUDIO_CACHE_DIR, TEMP_DIR, EXPORTS_DIR, REPORTS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)