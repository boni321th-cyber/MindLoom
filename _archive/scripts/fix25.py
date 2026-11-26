import pathlib
p = pathlib.Path("src/engines/lesson_player.py")
s = p.read_text(encoding="utf-8")
old = "      const ox = mid.x - 400, oy = mid.y - 255, ol = Math.hypot(ox, oy) || 1;\n      c = {x: mid.x + ox / ol * len * .28, y: mid.y + oy / ol * len * .28};"
new = """      const ia = spec.nodes.indexOf(A), ib = spec.nodes.indexOf(B), N2 = spec.nodes.length;
      const df = Math.abs(ia - ib);
      const adjacent = (df === 1 || df === N2 - 1);
      const recip = spec.edges.some(o => o.from === e.to && o.to === e.from);
      if (adjacent && !recip) {
        const ox = mid.x - 400, oy = mid.y - 255, ol = Math.hypot(ox, oy) || 1;
        c = {x: mid.x + ox / ol * len * .28, y: mid.y + oy / ol * len * .28};
      } else {
        c = {x: mid.x + (-dy / len) * len * .22, y: mid.y + (dx / len) * len * .22};
      }"""
print("player matches:", s.count(old))
if s.count(old) == 1:
    p.write_text(s.replace(old, new), encoding="utf-8")
