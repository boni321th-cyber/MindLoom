import pathlib

NEW_SHOWGRAPH = r"""function showGraph(g) {
  canvas.style.display = 'none'; jx.style.display = 'block';
  clearBoard(); prog = 0; shown = false;
  const padY = (g.ymax - g.ymin) * 0.2 || 1, padX = (g.xmax - g.xmin) * 0.05 || 1;
  board = JXG.JSXGraph.initBoard('jxgbox', {
    boundingbox: [g.xmin - padX, g.ymax + padY, g.xmax + padX, g.ymin - padY],
    axis: true, showCopyright: false, showNavigation: false, keepaspectratio: !!g.equal,
    pan: {enabled: false}, zoom: {enabled: false}
  });
  const bb = board.getBoundingBox();
  const W = bb[2] - bb[0], Hh = bb[1] - bb[3], lineH = Hh * 0.09;
  if (g.notes && g.notes.length) {
    g.notes.forEach((t, i) => {
      board.create('text', [bb[2] - W * 0.02, bb[1] - (i + 0.8) * lineH, t], {fontSize: 15, fixed: true, anchorX: 'right'});
    });
  } else {
    board.create('text', [g.xmin, g.ymax + padY * 0.6, g.title], {fontSize: 18, fixed: true});
  }
  const hasCurve = g.xs && g.xs.length > 1;
  const f = hasCurve ? interp(g) : null;
  if (g.curve !== 'none' && f) {
    curve = board.create('curve',
      [t => t, f, g.xmin, g.curve === 'draw' ? (() => g.xmin + (g.xmax - g.xmin) * prog) : g.xmax],
      {strokeColor: '#0077cc', strokeWidth: 3});
  }
  (g.plotted || []).forEach((p, k) => {
    const pt = board.create('point', [p.x, p.y], {name: p.label, size: 4, fixed: true, color: '#2e7d32', visible: k !== g.newIdx});
    if (k === g.newIdx) extras.push(pt);
  });
  (g.marksOld || []).forEach(p => {
    board.create('point', [p.x, p.y], {name: p.label, size: 5, fixed: true, color: '#e67e00'});
  });
  (g.marksNew || []).forEach(p => {
    extras.push(board.create('point', [p.x, p.y], {name: p.label, size: 5, fixed: true, color: '#e67e00', visible: false}));
  });
  (g.arrows || []).forEach(a => {
    board.create('arrow', [a.from, a.to], {strokeColor: a.color || '#d32f2f', strokeWidth: 3});
    if (a.label) { board.create('text', [a.to[0], a.to[1], a.label], {fontSize: 16, fixed: true, strokeColor: a.color || '#d32f2f'}); }
  });
  if (g.ball && f) {
    board.create('point', [() => g.xmin + (g.xmax - g.xmin) * prog, () => f(g.xmin + (g.xmax - g.xmin) * prog)],
                 {name: '', size: 7, color: '#d32f2f', fixed: true});
  }
  if (g.proj) {
    const P = g.proj;
    const y0 = bb[1] - lineH * 1.2, x0 = bb[0] + W * 0.05;
    const sl = board.create('slider', [[x0, y0], [x0 + W * 0.3, y0], [0, P.theta, 90]], {name: 'θ', snapWidth: 1});
    const th = () => sl.Value() * Math.PI / 180;
    board.create('curve', [t => P.u * Math.cos(th()) * t, t => P.u * Math.sin(th()) * t - 0.5 * P.g * t * t, 0,
                           () => 2 * P.u * Math.sin(th()) / P.g], {strokeColor: '#0077cc', strokeWidth: 3});
    board.create('text', [x0, y0 - lineH * 1.2, () => 'θ = ' + sl.Value().toFixed(0) + '°   পাল্লা = ' +
      (P.u * P.u * Math.sin(2 * th()) / P.g).toFixed(2) + ' m   সর্বোচ্চ উচ্চতা = ' +
      (Math.pow(P.u * Math.sin(th()), 2) / (2 * P.g)).toFixed(2) + ' m'], {fontSize: 15, fixed: true});
  }
  if (g.explore && curve) {
    try {
      const mid = g.xs[Math.floor(g.xs.length / 2)];
      const gl = board.create('glider', [mid, f(mid), curve], {name: '', size: 6, color: '#d32f2f'});
      board.create('text', [g.xmin, g.ymax + padY * 0.15,
        () => 'x = ' + gl.X().toFixed(2) + ',  y = ' + gl.Y().toFixed(2)], {fontSize: 16, fixed: true});
    } catch (e) {}
  }
}
"""

p = pathlib.Path("src/engines/lesson_player.py")
s = p.read_text(encoding="utf-8")
a = "function showGraph(g) {"
b = "const ansRow = document.getElementById('answerRow');"
print("markers:", s.count(a), s.count(b))
if s.count(a) == 1 and s.count(b) == 1 and s.index(a) < s.index(b):
    s = s[:s.index(a)] + NEW_SHOWGRAPH + s[s.index(b):]
old = "s.graph ? ' • লাল বিন্দুটা টেনে দেখুন' :"
new = "s.graph ? (s.graph.proj ? ' • স্লাইডার টেনে কোণ বদলাও' : ' • লাল বিন্দুটা টেনে দেখুন') :"
print("hold matches:", s.count(old))
if s.count(old) == 1:
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8")

p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ('["math", "science", "history", "bangla", "english"],',
  '["math", "physics", "science", "history", "bangla", "english"],'),
 ('"math": "গণিত (Math)",',
  '"math": "গণিত (Math)",\n            "physics": "পদার্থবিজ্ঞান (Physics)",'),
 ('"math": "y = x² - 3x + 2",',
  '"math": "y = x² - 3x + 2",\n        "physics": "20 m/s বেগে 30° কোণে ছোড়া বল",'),
 ("from src.engines.graph_topic import graph_topic_lesson",
  "from src.engines.graph_topic import graph_topic_lesson\nfrom src.engines.physics_lesson import physics_lesson"),
 ('if subject == "math" else None)',
  'if subject == "math" else (physics_lesson(topic, level) if subject == "physics" else None))'),
]
for old, new in pairs:
    print("app matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
