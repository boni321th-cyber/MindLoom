import pathlib
p = pathlib.Path("src/engines/equation_lesson.py")
s = p.read_text(encoding="utf-8")
old = 'tx = "x" if abs(c1) == 1 else _num(abs(c1)) + "x"'
new = 'tx = "x" if abs(c1) == 1 else (_num(abs(c1)) + "x" if abs(c1).q == 1 else "(" + _num(abs(c1)) + ")x")'
print("matches:", s.count(old))
if s.count(old) == 1:
    p.write_text(s.replace(old, new), encoding="utf-8")
