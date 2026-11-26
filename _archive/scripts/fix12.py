import pathlib
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ("from src.engines.lesson_player import LessonPlayer",
  "from src.engines.lesson_player import LessonPlayer\nfrom src.engines.equation_lesson import equation_lesson"),
 ('new_lesson = managers[\'ai\'].generate_lesson(subject, topic, "Bengali", level)',
  'new_lesson = (equation_lesson(topic, level) if subject == "math" else None) or managers[\'ai\'].generate_lesson(subject, topic, "Bengali", level)'),
 ("    if not isinstance(step, dict):\n        return []",
  '    if isinstance(step, dict) and "draw" not in step and "text" in step:\n        return [step]\n    if not isinstance(step, dict):\n        return []'),
]
for old, new in pairs:
    print("matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
