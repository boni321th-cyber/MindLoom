import pathlib
p = pathlib.Path("src/engines/graph_spec.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ('"label": "x = " + _fmt(rv.real)})', '"label": "x = " + _fmt(rv.real), "kind": "root"})'),
 ('"label": "(" + _fmt(vx) + ", " + _fmt(vy) + ")"})', '"label": "(" + _fmt(vx) + ", " + _fmt(vy) + ")", "kind": "vertex"})'),
 ('"label": "(0, " + _fmt(y0) + ")"})', '"label": "(0, " + _fmt(y0) + ")", "kind": "intercept"})'),
]
for old, new in pairs:
    print("matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
