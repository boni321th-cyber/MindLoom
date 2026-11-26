import pathlib
p = pathlib.Path("src/ai_engine.py")
s = p.read_text(encoding="utf-8")
c = s.count("using Bengali digits (?-?)")
print("matches:", c)
if c == 1:
    s = s.replace("using Bengali digits (?-?)", "using Bengali digits")
    p.write_text(s, encoding="utf-8")
