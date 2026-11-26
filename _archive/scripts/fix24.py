import pathlib

ICONS = r"""  heart: (g, s) => {
    sv('path', {d: `M0 ${s * .4} C ${-s * .62} ${-s * .02} ${-s * .32} ${-s * .5} 0 ${-s * .16} C ${s * .32} ${-s * .5} ${s * .62} ${-s * .02} 0 ${s * .4} Z`, fill: '#e53935', stroke: '#b71c1c', 'stroke-width': 2.5}, g);
  },
  gear: (g, s) => {
    for (let i = 0; i < 8; i++) { sv('rect', {x: -s * .07, y: -s * .46, width: s * .14, height: s * .17, fill: '#78909c', transform: `rotate(${i * 45})`}, g); }
    sv('circle', {r: s * .33, fill: '#90a4ae', stroke: '#546e7a', 'stroke-width': 2}, g);
    sv('circle', {r: s * .13, fill: '#fff'}, g);
  },
  bolt: (g, s) => {
    sv('polygon', {points: `${s * .1},${-s * .5} ${-s * .26},${s * .05} ${-s * .02},${s * .05} ${-s * .12},${s * .5} ${s * .28},${-s * .1} ${s * .04},${-s * .1}`, fill: '#fdd835', stroke: '#f9a825', 'stroke-width': 2}, g);
  },
  flask: (g, s) => {
    sv('path', {d: `M${-s * .1} ${-s * .46} L${-s * .1} ${-s * .1} L${-s * .4} ${s * .38} L${s * .4} ${s * .38} L${s * .1} ${-s * .1} L${s * .1} ${-s * .46} Z`, fill: '#e0f7fa', stroke: '#00838f', 'stroke-width': 2.5}, g);
    sv('polygon', {points: `${-s * .26},${s * .14} ${s * .26},${s * .14} ${s * .4},${s * .38} ${-s * .4},${s * .38}`, fill: '#4dd0e1'}, g);
  },
  person: (g, s) => {
    sv('circle', {cx: 0, cy: -s * .24, r: s * .15, fill: '#ffcc80', stroke: '#e65100', 'stroke-width': 2}, g);
    sv('path', {d: `M${-s * .26} ${s * .46} C ${-s * .26} ${s * .02} ${s * .26} ${s * .02} ${s * .26} ${s * .46} Z`, fill: '#7e57c2', stroke: '#4527a0', 'stroke-width': 2}, g);
  },
  fire: (g, s) => {
    sv('path', {d: `M0 ${-s * .5} C ${s * .15} ${-s * .25} ${s * .4} ${-s * .1} ${s * .3} ${s * .2} C ${s * .25} ${s * .44} ${-s * .25} ${s * .44} ${-s * .3} ${s * .2} C ${-s * .38} ${-s * .06} ${-s * .1} ${-s * .16} 0 ${-s * .5} Z`, fill: '#ff7043', stroke: '#d84315', 'stroke-width': 2}, g);
    sv('path', {d: `M0 ${-s * .12} C ${s * .1} ${s * .02} ${s * .16} ${s * .16} ${s * .08} ${s * .3} C ${s * .02} ${s * .38} ${-s * .1} ${s * .36} ${-s * .14} ${s * .26} C ${-s * .18} ${s * .12} ${-s * .06} 0 0 ${-s * .12} Z`, fill: '#ffd54f'}, g);
  },
  sprout: (g, s) => {
    sv('ellipse', {cx: 0, cy: s * .4, rx: s * .4, ry: s * .1, fill: '#8d6e63'}, g);
    sv('path', {d: `M0 ${s * .38} L0 ${-s * .1}`, stroke: '#388e3c', 'stroke-width': 4, fill: 'none', 'stroke-linecap': 'round'}, g);
    sv('ellipse', {cx: -s * .2, cy: -s * .12, rx: s * .22, ry: s * .1, transform: `rotate(-30 ${-s * .2} ${-s * .12})`, fill: '#66bb6a', stroke: '#2e7d32', 'stroke-width': 2}, g);
    sv('ellipse', {cx: s * .2, cy: -s * .22, rx: s * .22, ry: s * .1, transform: `rotate(30 ${s * .2} ${-s * .22})`, fill: '#81c784', stroke: '#2e7d32', 'stroke-width': 2}, g);
  },
  book: (g, s) => {
    sv('rect', {x: -s * .42, y: -s * .3, width: s * .84, height: s * .6, rx: s * .04, fill: '#fff8e1', stroke: '#6d4c41', 'stroke-width': 2.5}, g);
    sv('line', {x1: 0, y1: -s * .3, x2: 0, y2: s * .3, stroke: '#6d4c41', 'stroke-width': 2}, g);
    [-.14, 0, .14].forEach(y => {
      sv('line', {x1: -s * .34, y1: s * y, x2: -s * .08, y2: s * y, stroke: '#a1887f', 'stroke-width': 2}, g);
      sv('line', {x1: s * .08, y1: s * y, x2: s * .34, y2: s * y, stroke: '#a1887f', 'stroke-width': 2}, g);
    });
  },
  river: (g, s) => {"""

p = pathlib.Path("src/engines/lesson_player.py")
s = p.read_text(encoding="utf-8")
old = "  river: (g, s) => {"
print("player matches:", s.count(old))
if s.count(old) == 1:
    p.write_text(s.replace(old, ICONS), encoding="utf-8")

p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ("from src.engines.concepts import concept_lesson",
  "from src.engines.concepts import concept_lesson\nfrom src.engines.diagram_lesson import diagram_lesson"),
 ('(concept_lesson(topic, level) if subject == "science" else None)',
  '((concept_lesson(topic, level) or diagram_lesson(topic, level, managers[\'ai\'])) if subject == "science" else None)'),
 ("LessonPlayer.generate_html(items, meta, DIAGRAMS)",
  'LessonPlayer.generate_html(items, meta, {**DIAGRAMS, **lesson.get("_diagrams", {})})'),
]
for old, new in pairs:
    c = s.count(old)
    print("app matches:", c)
    if c == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
