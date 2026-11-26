import pathlib
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ("from src.engines.chem_lesson import chem_lesson",
  "from src.engines.chem_lesson import chem_lesson\nfrom src.engines.concepts import concept_lesson\nfrom src.engines.diagrams import DIAGRAMS"),
 ('(chem_lesson(topic, level) if subject == "chemistry" else None)))',
  '(chem_lesson(topic, level) if subject == "chemistry" else (concept_lesson(topic, level) if subject == "science" else None))))'),
 ('"science": "পানির সংকেত: H₂O",', '"science": "সালোকসংশ্লেষণ",'),
 ("LessonPlayer.generate_html(items, meta)", "LessonPlayer.generate_html(items, meta, DIAGRAMS)"),
]
for old, new in pairs:
    c = s.count(old)
    print("app matches:", c)
    if c == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
