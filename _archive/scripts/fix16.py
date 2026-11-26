import pathlib
for path, pairs in {
    "src/engines/lesson_player.py": [('id="iinfo"', 'id="info"'), ("একাধধিক", "একাধিক")],
    "src/engines/equation_lesson.py": [('"_levell"', '"_level"')],
}.items():
    p = pathlib.Path(path)
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        print(path, old, "found:", s.count(old))
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
