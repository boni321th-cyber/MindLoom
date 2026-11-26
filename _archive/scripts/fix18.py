import pathlib
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ('layout="centered"', 'layout="wide"'),
 ("height=640)", "height=820)"),
]
for old, new in pairs:
    print("matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
