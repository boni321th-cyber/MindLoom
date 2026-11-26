import pathlib
def patch(path, pairs):
    p = pathlib.Path(path); s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old); print(path, "| matches:", c)
        if c == 1: s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")

patch("src/engines/voice_engine.py", [
    ('self.rate = "-20%"', 'self.rate = "-8%"'),
    ('self.pitch = "+0Hz"', 'self.pitch = "+3Hz"'),
    ("|{self.rate}|", "|{self.rate}|{self.pitch}|"),
])
patch("src/ai_engine.py", [
    ("natural spoken style, using Bengali digits",
     "warm conversational spoken style like a teacher talking to one student (short sentences, small connecting words such as আচ্ছা, দেখো, তাহলে), using Bengali digits"),
])
