import pathlib
p = pathlib.Path("src/engines/lesson_player.py")
s = p.read_text(encoding="utf-8")

pairs = [
 ("let idx = 0, started = false, finished = false, lines = [], totalChars = 0;",
  "let idx = 0, started = false, finished = false, lines = [], totalChars = 0, prevLines = [];"),
 ("lines = wrap(s.text);",
  "lines = wrap(s.text); prevLines = s.prev ? wrap(s.prev) : [];"),
 ("if (s.hold) { infoEl.textContent += ' • লাল বিন্দুটা টেনে দেখুন'; }",
  "if (s.hold) { infoEl.textContent += s.graph ? ' • লাল বিন্দুটা টেনে দেখুন' : ' • নিজে করে দেখো, তারপর \"পরের\" চাপো'; }"),
]
for old, new in pairs:
    print("matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)

NEWBLOCK = r"""    let remaining = Math.floor(progress * totalChars);
    const all = prevLines.length + lines.length;
    const lh = Math.min(50, Math.floor(260 / Math.max(1, all)));
    const fs = Math.max(22, Math.min(32, lh - 10));
    ctx.font = 'bold ' + fs + "px 'Nirmala UI', sans-serif";
    ctx.textBaseline = 'middle';
    const startY = all <= 1 ? canvas.height / 2 : Math.max(lh / 2 + 6, (canvas.height - 44 - all * lh) / 2 + lh / 2);
    ctx.fillStyle = '#9aa0a6';
    for (let i = 0; i < prevLines.length; i++) { ctx.fillText(prevLines[i].join(''), 60, startY + i * lh); }
    ctx.fillStyle = '#ffffff';
    let penX = 60, penY = startY + prevLines.length * lh;
    for (let i = 0; i < lines.length; i++) {
      const take = Math.min(lines[i].length, Math.max(0, remaining));
      const vis = lines[i].slice(0, take).join('');
      const y = startY + (prevLines.length + i) * lh;
      ctx.fillText(vis, 60, y);
      if (take > 0) { penX = 60 + ctx.measureText(vis).width + 6; penY = y; }
      remaining -= lines[i].length;
    }
    if (s.audio && !player.paused && progress < 1) {
      ctx.beginPath(); ctx.arc(penX, penY, 8, 0, Math.PI * 2);
      ctx.fillStyle = '#ffc107'; ctx.fill();
    }
    if (s.note && progress > 0.25) {
      ctx.font = "20px 'Nirmala UI', sans-serif"; ctx.fillStyle = '#ffc107';
      ctx.fillText(s.note, 60, canvas.height - 20);
    }
  }
"""
a = "    let remaining = Math.floor(progress * totalChars);"
b = "  toggle.textContent = finished"
print("block markers:", s.count(a), s.count(b))
if s.count(a) == 1 and s.count(b) == 1:
    s = s[:s.index(a)] + NEWBLOCK + s[s.index(b):]
p.write_text(s, encoding="utf-8")
