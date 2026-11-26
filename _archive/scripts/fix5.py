import pathlib
def patch(path, pairs):
    p = pathlib.Path(path); s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old); print(path, "| matches:", c)
        if c == 1: s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")

LEVEL_METHOD = '''    def _level_rules(self, level: str) -> str:
        common = (
            "TEACHING RULES FOR EVERY STEP: before any calculation or action, say WHY you are doing it, "
            "not only what you do. Name the idea in plain words. The last step must give the student one "
            "practice question to try (still exactly one say and one draw). "
        )
        levels = {
            "beginner": (
                "STUDENT LEVEL: complete beginner with no prior knowledge. Define every term in plain words the first "
                "time it appears. Start with a simple everyday example or comparison before the formal method. "
                "One small idea per step. Use 7 to 10 steps. Finish with a one-line recap, then the practice question."
            ),
            "intermediate": (
                "STUDENT LEVEL: intermediate, knows the basics. Skip basic definitions. Explain the reasoning behind "
                "each key step in one sentence and point out one common mistake students make. Use 5 to 7 steps."
            ),
            "advanced": (
                "STUDENT LEVEL: advanced, strong background. Be concise. Focus on the underlying principle, why the "
                "method works, an alternative method, and edge cases. Use 4 to 6 steps. End with a challenge question."
            ),
        }
        return common + levels.get(level, levels["beginner"])

'''

patch("src/ai_engine.py", [
    ('def generate_lesson(self, subject: str, topic: str, voice_lang: str = "Bengali") -> dict:',
     LEVEL_METHOD + '    def generate_lesson(self, subject: str, topic: str, voice_lang: str = "Bengali", level: str = "beginner") -> dict:'),
    ("subject = subject.strip().lower()",
     "subject = subject.strip().lower()\n        level_rules = self._level_rules(level)"),
    ("Subject: {subject}", "{level_rules}\nSubject: {subject}"),
])

patch("app.py", [
    ('if st.button("✨ নতুন পাঠ তৈরি করুন"',
     'level = st.selectbox("শিক্ষার্থীর স্তর", ["beginner", "intermediate", "advanced"], format_func=lambda k: {"beginner": "একেবারে নতুন", "intermediate": "মাঝারি", "advanced": "উন্নত"}[k])\n\n    if st.button("✨ নতুন পাঠ তৈরি করুন"'),
    ('managers[\'ai\'].generate_lesson(subject, topic, "Bengali")',
     'managers[\'ai\'].generate_lesson(subject, topic, "Bengali", level)'),
])
