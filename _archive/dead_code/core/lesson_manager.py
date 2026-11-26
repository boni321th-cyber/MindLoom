"""
MindLoom Lesson Manager
লেসন লোড, লিস্ট এবং ম্যানেজ করে।
"""

import json
from pathlib import Path

from .config import LESSONS_DIR, GENERATED_DIR, ensure_directories


# বিষয়ের বাংলা নাম
SUBJECT_LABELS = {
    "math": "🔢 গণিত",
    "physics": "⚛️ পদার্থবিজ্ঞান",
    "chemistry": "🧪 রসায়ন",
    "biology": "🧬 জীববিজ্ঞান",
    "bangla": "📖 বাংলা",
    "english": "🔤 ইংরেজি",
    "history": "📜 ইতিহাস",
    "civics": "🏛️ পৌরনীতি",
    "geography": "🗺️ ভূগোল",
    "economics": "💰 অর্থনীতি",
    "statistics": "📊 পরিসংখ্যান",
    "computer": "💻 কম্পিউটার",
    "music": "🎵 সঙ্গীত",
    "science": "🔬 বিজ্ঞান",
}


class LessonManager:
    """লেসন ম্যানেজমেন্ট সিস্টেম"""

    def __init__(self):
        ensure_directories()

    def list_lessons(self, subject: str = None):
        """
        সব লেসনের তালিকা দেয়।
        subject দিলে শুধু সেই বিষয়ের লেসন দেয়।
        """
        lessons = []

        # static lessons (data/lessons/)
        for path in LESSONS_DIR.rglob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                lesson_subject = data.get("subject", path.parent.name)

                if subject and lesson_subject != subject:
                    continue

                lessons.append({
                    "subject": lesson_subject,
                    "title": data.get("title", path.stem),
                    "path": str(path),
                    "source": "static"
                })
            except Exception as e:
                print(f"⚠️ লেসন লোড এরর ({path}): {e}")

        # generated lessons (data/generated/)
        for path in GENERATED_DIR.rglob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                lesson_subject = data.get("subject", path.parent.name)

                if subject and lesson_subject != subject:
                    continue

                lessons.append({
                    "subject": lesson_subject,
                    "title": data.get("title", path.stem),
                    "path": str(path),
                    "source": "generated"
                })
            except Exception as e:
                print(f"⚠️ লেসন লোড এরর ({path}): {e}")

        return lessons

    def load_lesson(self, path: str) -> dict:
        """একটি লেসন লোড করে"""
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def save_generated_lesson(self, lesson: dict) -> Path:
        """নতুন তৈরি করা লেসন সেভ করে"""
        ensure_directories()

        subject = lesson.get("subject", "misc")
        title = lesson.get("title", "lesson")

        # ফোল্ডার তৈরি করি
        folder = GENERATED_DIR / subject
        folder.mkdir(parents=True, exist_ok=True)

        # ফাইলের নাম তৈরি করি
        safe_name = "".join(c if c.isalnum() else "_" for c in title)[:50]
        path = folder / f"{safe_name}.json"

        # সেভ করি
        path.write_text(
            json.dumps(lesson, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        return path