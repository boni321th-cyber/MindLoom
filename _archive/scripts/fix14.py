import pathlib
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ("from src.engines.equation_lesson import equation_lesson",
  "from src.engines.equation_lesson import equation_lesson\nfrom src.engines.quadratic_lesson import quadratic_lesson"),
 ('(equation_lesson(topic, level) if subject == "math" else None)',
  '((equation_lesson(topic, level) or quadratic_lesson(topic, level)) if subject == "math" else None)'),
]
for old, new in pairs:
    print("matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
