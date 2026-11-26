import pathlib

CSS = r""" #page.scene{columns:auto;column-width:auto;column-count:1;display:flex;align-items:center;justify-content:center;padding:4px;background-image:none;background-color:#eef6ff}
 .scenebox{width:100%;height:100%}
 .dsvg{width:100%;height:100%;display:block}
 .dsvg .edge,.dsvg .node{transition:opacity .45s}
 .dsvg .edge.off{opacity:.1}
 .dsvg .node.off{opacity:.3}
 .dsvg .edge.sel .main{stroke-width:7px}
 .dsvg .dtitle{font-size:20px;font-weight:600;fill:#1b2733}
 .dsvg .dnl{font-size:14.5px;font-weight:600;fill:#1b2733}
 .dsvg .dns{font-size:12px;fill:#607d8b}
 .dsvg .del{font-size:13.5px;font-weight:600;fill:#263238;stroke:#fff;stroke-width:5px;paint-order:stroke}
 .dsvg .dbn{font-size:13px;font-weight:700;fill:#fff}
</style></head><body>"""

ENGINE = r"""const DNS = 'http://www.w3.org/2000/svg';
function sv(tag, a, p) { const e = document.createElementNS(DNS, tag); for (const k in a) { e.setAttribute(k, a[k]); } if (p) { p.appendChild(e); } return e; }
const DBN = s => String(s).replace(/[0-9]/g, d => '০১২৩৪৫৬৭৮৯'[d]);
const DCARD = {w: 176, h: 84}, DBIG = {w: 196, h: 124};
function dwrap(s, max) {
  const out = []; let cur = '';
  String(s).split(' ').forEach(w => {
    const t = cur ? cur + ' ' + w : w;
    if (cur && t.length > max) { out.push(cur); cur = w; } else { cur = t; }
  });
  if (cur) { out.push(cur); }
  return out;
}
const DICONS = {
  sun: (g, s) => {
    sv('circle', {r: s * .27, fill: '#ffd54f', stroke: '#ffa000', 'stroke-width': 2}, g);
    for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; sv('line', {x1: Math.cos(a) * s * .38, y1: Math.sin(a) * s * .38, x2: Math.cos(a) * s * .52, y2: Math.sin(a) * s * .52, stroke: '#ffa000', 'stroke-width': 3, 'stroke-linecap': 'round'}, g); }
  },
  drop: (g, s) => {
    sv('path', {d: `M0 ${-s * .5} C ${s * .34} ${-s * .1} ${s * .36} ${s * .28} 0 ${s * .44} C ${-s * .36} ${s * .28} ${-s * .34} ${-s * .1} 0 ${-s * .5} Z`, fill: '#42a5f5', stroke: '#1565c0', 'stroke-width': 2}, g);
    sv('path', {d: `M${-s * .14} ${s * .1} Q${-s * .12} ${s * .26} ${s * .03} ${s * .29}`, stroke: '#e3f2fd', 'stroke-width': 3, fill: 'none', 'stroke-linecap': 'round'}, g);
  },
  bubble: (g, s, n) => {
    sv('circle', {r: s * .4, fill: n.bc || '#90a4ae', stroke: '#546e7a', 'stroke-width': 2}, g);
    const t = sv('text', {y: s * .09, 'text-anchor': 'middle', 'font-size': s * .27, 'font-weight': 700, fill: '#fff'}, g); t.textContent = n.text || '';
  },
  leaf: (g, s) => {
    sv('path', {d: `M${-s * .46} ${s * .22} C ${-s * .42} ${-s * .4} ${s * .18} ${-s * .52} ${s * .46} ${-s * .36} C ${s * .42} ${s * .2} ${-s * .06} ${s * .46} ${-s * .46} ${s * .22} Z`, fill: '#66bb6a', stroke: '#2e7d32', 'stroke-width': 2.5}, g);
    sv('path', {d: `M${-s * .46} ${s * .22} Q0 ${-s * .02} ${s * .4} ${-s * .3}`, stroke: '#1b5e20', 'stroke-width': 2, fill: 'none'}, g);
    [[-.2, .1, -.15, -.12], [0, 0, .05, -.2], [.2, -.1, .22, -.3]].forEach(v => sv('line', {x1: s * v[0], y1: s * v[1], x2: s * v[2], y2: s * v[3], stroke: '#1b5e20', 'stroke-width': 1.5}, g));
  },
  hex: (g, s) => {
    sv('polygon', {points: `0,${-s * .42} ${s * .36},${-s * .21} ${s * .36},${s * .21} 0,${s * .42} ${-s * .36},${s * .21} ${-s * .36},${-s * .21}`, fill: '#ffb74d', stroke: '#e65100', 'stroke-width': 2.5}, g);
  },
  cloud: (g, s) => {
    [[-.2, .05, .2], [.04, -.1, .27], [.3, .06, .19]].forEach(c => sv('circle', {cx: s * c[0], cy: s * c[1], r: s * c[2], fill: '#eceff1', stroke: '#90a4ae', 'stroke-width': 2}, g));
    sv('rect', {x: -s * .32, y: s * .05, width: s * .76, height: s * .2, rx: s * .1, fill: '#eceff1'}, g);
  },
  rain: (g, s) => {
    DICONS.cloud(g, s * .9);
    [0, 1, 2].forEach(i => sv('line', {x1: s * (-.2 + .22 * i), y1: s * .3, x2: s * (-.27 + .22 * i), y2: s * .48, stroke: '#1e88e5', 'stroke-width': 3, 'stroke-linecap': 'round'}, g));
  },
  sea: (g, s) => {
    sv('rect', {x: -s * .46, y: -s * .28, width: s * .92, height: s * .56, rx: s * .1, fill: '#4fc3f7', stroke: '#0277bd', 'stroke-width': 2}, g);
    [-.1, .12].forEach(y => sv('path', {d: `M${-s * .38} ${s * y} q${s * .1} ${-s * .1} ${s * .19} 0 t${s * .19} 0 t${s * .19} 0 t${s * .19} 0`, stroke: '#e1f5fe', 'stroke-width': 3, fill: 'none', 'stroke-linecap': 'round'}, g));
  },
  vapor: (g, s) => {
    [-.22, 0, .22].forEach(x => sv('path', {d: `M${s * x} ${s * .4} q${s * .12} ${-s * .18} 0 ${-s * .36} t0 ${-s * .36}`, stroke: '#78909c', 'stroke-width': 3, fill: 'none', 'stroke-linecap': 'round'}, g));
  },
  river: (g, s) => {
    const d = `M${-s * .4} ${-s * .32} C ${s * .1} ${-s * .3} ${-s * .2} ${s * .12} ${s * .4} ${s * .32}`;
    sv('path', {d: d, stroke: '#29b6f6', 'stroke-width': s * .2, fill: 'none', 'stroke-linecap': 'round'}, g);
    sv('path', {d: d, stroke: '#b3e5fc', 'stroke-width': s * .06, fill: 'none', 'stroke-linecap': 'round'}, g);
  }
};
function dpoint(a, c, b, t) { const u = 1 - t; return {x: u * u * a.x + 2 * u * t * c.x + t * t * b.x, y: u * u * a.y + 2 * u * t * c.y + t * t * b.y}; }
function danchor(n, toward) {
  const d = n.big ? DBIG : DCARD, hw = d.w / 2 + 4, hh = d.h / 2 + 4;
  const dx = toward.x - n.x, dy = toward.y - n.y;
  const k = Math.min(Math.abs(dx) > 0 ? hw / Math.abs(dx) : 1e9, Math.abs(dy) > 0 ? hh / Math.abs(dy) : 1e9);
  return {x: n.x + dx * k, y: n.y + dy * k};
}
function drawDiagram(svgEl, spec) {
  const defs = sv('defs', {}, svgEl);
  const bg = sv('linearGradient', {id: 'dqBg', x1: 0, y1: 0, x2: 0, y2: 1}, defs);
  sv('stop', {offset: 0, 'stop-color': '#e6f4ff'}, bg); sv('stop', {offset: 1, 'stop-color': '#fbfdff'}, bg);
  const f = sv('filter', {id: 'dqSh', x: '-20%', y: '-20%', width: '140%', height: '150%'}, defs);
  sv('feDropShadow', {dx: 0, dy: 3, stdDeviation: 3, 'flood-color': '#000', 'flood-opacity': .18}, f);
  sv('rect', {width: 800, height: 480, fill: 'url(#dqBg)'}, svgEl);
  const tt = sv('text', {x: 400, y: 30, 'text-anchor': 'middle', 'class': 'dtitle'}, svgEl); tt.textContent = spec.title;
  if (spec.layout === 'cycle') {
    const N = spec.nodes.length;
    spec.nodes.forEach((n, i) => { const a = -Math.PI / 2 + i * 2 * Math.PI / N; n.x = 400 + 290 * Math.cos(a); n.y = 255 + 165 * Math.sin(a); });
  }
  const nm = {}; spec.nodes.forEach(n => { nm[n.id] = n; });
  const edgeEls = [];
  spec.edges.forEach((e, i) => {
    const A = nm[e.from], B = nm[e.to];
    if (!A || !B) { return; }
    const mid = {x: (A.x + B.x) / 2, y: (A.y + B.y) / 2};
    const dx = B.x - A.x, dy = B.y - A.y, len = Math.hypot(dx, dy) || 1;
    let c;
    if (spec.layout === 'cycle') {
      const ox = mid.x - 400, oy = mid.y - 255, ol = Math.hypot(ox, oy) || 1;
      c = {x: mid.x + ox / ol * len * .28, y: mid.y + oy / ol * len * .28};
    } else {
      const bend = e.bend || 0;
      c = {x: mid.x + (-dy / len) * len * bend, y: mid.y + (dx / len) * len * bend};
    }
    const a = danchor(A, c), b = danchor(B, c);
    const d = `M${a.x} ${a.y} Q${c.x} ${c.y} ${b.x} ${b.y}`;
    const g = sv('g', {'class': 'edge on'}, svgEl);
    const mk = sv('marker', {id: 'dqMk' + i, markerWidth: 10, markerHeight: 10, refX: 8, refY: 5, orient: 'auto'}, defs);
    sv('path', {d: 'M0,0 L10,5 L0,10 z', fill: A.color}, mk);
    sv('path', {d: d, fill: 'none', stroke: A.color, 'stroke-width': 4.5, 'stroke-linecap': 'round', 'marker-end': `url(#dqMk${i})`, 'class': 'main', opacity: .9}, g);
    [0, 1].forEach(k => {
      const dot = sv('circle', {r: 5.5, fill: '#fff', stroke: A.color, 'stroke-width': 2.5}, g);
      sv('animateMotion', {path: d, dur: '3s', begin: (k * 1.5) + 's', repeatCount: 'indefinite'}, dot);
    });
    const p1 = dpoint(a, c, b, .5);
    const lb = sv('text', {x: p1.x, y: p1.y - 14, 'text-anchor': 'middle', 'class': 'del'}, g); lb.textContent = e.label;
    const p0 = dpoint(a, c, b, .2);
    sv('circle', {cx: p0.x, cy: p0.y, r: 13, fill: A.color}, g);
    const nt = sv('text', {x: p0.x, y: p0.y + 5, 'text-anchor': 'middle', 'class': 'dbn'}, g); nt.textContent = DBN(e.step);
    edgeEls.push({g: g, e: e});
  });
  const nodeEls = {};
  spec.nodes.forEach(n => {
    const d = n.big ? DBIG : DCARD;
    const g = sv('g', {transform: `translate(${n.x},${n.y})`, 'class': 'node on'}, svgEl);
    sv('rect', {x: -d.w / 2, y: -d.h / 2, width: d.w, height: d.h, rx: 18, fill: '#fff', stroke: n.color, 'stroke-width': 3.5, filter: 'url(#dqSh)'}, g);
    const ig = sv('g', {transform: `translate(${-d.w / 2 + (n.big ? 50 : 44)},0)`}, g);
    (DICONS[n.icon] || DICONS.bubble)(ig, n.big ? 74 : 58, n);
    const lines = dwrap(n.label, n.big ? 12 : 11).concat(n.sub ? [n.sub] : []);
    const y0 = -(lines.length - 1) * 9;
    lines.forEach((ln, i) => {
      const t = sv('text', {x: -d.w / 2 + (n.big ? 90 : 78), y: y0 + i * 18 + 5, 'class': (n.sub && i === lines.length - 1) ? 'dns' : 'dnl'}, g);
      t.textContent = ln;
    });
    nodeEls[n.id] = g;
  });
  return {edgeEls: edgeEls, nodeEls: nodeEls};
}
function showScene(s) {
  page.classList.add('scene');
  const spec = DIAGRAMS[s.diagram];
  const holder = document.createElement('div'); holder.className = 'scenebox'; page.appendChild(holder);
  const svgEl = document.createElementNS(DNS, 'svg'); svgEl.setAttribute('viewBox', '0 0 800 480'); svgEl.setAttribute('class', 'dsvg'); holder.appendChild(svgEl);
  if (!spec) { holder.textContent = '(ছবির ছাঁচ পাওয়া যায়নি)'; return; }
  scene = {id: s.diagram, svg: svgEl, R: drawDiagram(svgEl, spec)};
  sceneFocus(s.focus || 0);
}
function sceneFocus(n) {
  if (!scene) { return; }
  const R2 = scene.R;
  R2.edgeEls.forEach(x => {
    const hit = (n === 0 || x.e.step === n);
    x.g.setAttribute('class', 'edge ' + (hit ? 'on' : 'off') + (n > 0 && x.e.step === n ? ' sel' : ''));
  });
  const act = new Set();
  if (n > 0) { R2.edgeEls.forEach(x => { if (x.e.step === n) { act.add(x.e.from); act.add(x.e.to); } }); }
  for (const id in R2.nodeEls) { R2.nodeEls[id].setAttribute('class', 'node ' + (n === 0 || act.has(id) ? 'on' : 'off')); }
}
function addStaticBlock(st, k) {
  if (st.diagram) { return; }"""

p = pathlib.Path("src/engines/lesson_player.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ("</style></head><body>", CSS),
 ("const META = __META_JSON__;", "const META = __META_JSON__;\nconst DIAGRAMS = __DIAGRAMS_JSON__;"),
 ("let boards = [], gcount = 0, curText = null, curGraph = null;", "let boards = [], gcount = 0, curText = null, curGraph = null, scene = null;"),
 ("  boards = []; page.innerHTML = ''; curText = null; curGraph = null;",
  "  boards = []; page.innerHTML = ''; curText = null; curGraph = null; page.classList.remove('scene'); scene = null;"),
 ("function addStaticBlock(st, k) {", ENGINE),
 ("function addCurrentStatic(s) {", "function addCurrentStatic(s) {\n  if (s.diagram) { return; }"),
 ("function addCurrent(s) {", "function addCurrent(s) {\n  if (s.diagram) { showScene(s); return; }"),
 ("  const s = steps[idx];\n  clearPage();\n  for (let k = 0; k < idx; k++) {",
  "  const s = steps[idx];\n  const keepScene = !!(s.diagram && scene && scene.id === s.diagram && page.classList.contains('scene'));\n  if (!keepScene) { clearPage(); }\n  for (let k = 0; k < idx && !s.diagram; k++) {"),
 ("  addCurrent(s);\n  if (!fits()) { clearPage(); addCurrent(s); }",
  "  if (keepScene) { sceneFocus(s.focus || 0); } else { addCurrent(s); }\n  if (!s.diagram && !fits()) { clearPage(); addCurrent(s); }"),
 ('def generate_html(cls, items, meta=""):', 'def generate_html(cls, items, meta="", diagrams=None):'),
 ('        return cls.TEMPLATE.replace("__STEPS_JSON__", data).replace("__META_JSON__", m)',
  r'''        dj = json.dumps(diagrams or {}, ensure_ascii=False).replace("</", "<\\/")
        return cls.TEMPLATE.replace("__STEPS_JSON__", data).replace("__META_JSON__", m).replace("__DIAGRAMS_JSON__", dj)'''),
]
for old, new in pairs:
    c = s.count(old)
    print("player matches:", c)
    if c == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
