import pathlib
p = pathlib.Path("src/ai_engine.py")
s = p.read_text(encoding="utf-8")
old = "        def _level_rules(self, level: str) -> str:"
new = "    def _level_rules(self, level: str) -> str:"
print("matches:", s.count(old))
if s.count(old) == 1:
    p.write_text(s.replace(old, new), encoding="utf-8")
