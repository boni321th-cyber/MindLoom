import json

class LessonPlayer:
    """Classroom-board player: writes down a column, then continues in the next column, erases when full."""

    TEMPLATE = r"""<!DOCTYPE html>
<html lang="bn"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;600;700&family=Hind+Siliguri:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsxgraph@1.14.0/distrib/jsxgraph.css">
<script src="https://cdn.jsdelivr.net/npm/jsxgraph@1.14.0/distrib/jsxgraphcore.js" charset="UTF-8"></script>
<style>
 *{box-sizing:border-box;margin:0;padding:0}
 html,body{height:100%}
 body{background:#ffffff;font-family:'Roboto','Hind Siliguri','Nirmala UI','Segoe UI',sans-serif;color:#202124;display:flex;flex-direction:column;padding:0;gap:10px}
 #page{flex:1;min-height:0;overflow:auto;background-color:#ffffff;border-radius:0;border:0;padding:0 20px;
   column-width:auto;column-count:1;column-gap:0;column-rule:0;column-fill:auto;
   background-image:none}
 .block{break-inside:avoid;page-break-inside:avoid}
 .block.cur{background:rgba(255,235,59,.16)}
 .block.more{background:rgba(0,212,170,.14)}
 .line{font-size:26px;line-height:36px;min-height:36px;color:#1a237e;white-space:pre-wrap;word-break:break-word}
 .line .h{visibility:hidden}
 .sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
 .handwriting-canvas{display:block;width:100%;max-width:820px;height:auto;aspect-ratio:800/340;background:#1a1a1a;border:2px solid #00d4aa;border-radius:10px}
 .note{font-size:20px;line-height:36px;color:#c62828;padding-left:14px}
 .gbox{width:100%;height:324px;background:rgba(255,255,255,.88);border:1px dashed #9aa5b1;border-radius:6px;break-inside:avoid}
 .pen{display:inline-block;width:10px;height:10px;background:#ffb300;border-radius:50%;margin-left:5px;vertical-align:middle}
 #cap{background:#f8f9fa;color:#202124;border-left:3px solid #1a73e8;padding:10px 14px;border-radius:8px;font-size:1rem;line-height:1.55;min-height:40px;max-height:76px;overflow:auto;font-family:'Roboto','Hind Siliguri','Nirmala UI',sans-serif}
 .bar{display:flex;gap:6px;align-items:center;flex-wrap:wrap;font-family:'Hind Siliguri','Nirmala UI',sans-serif}
 button{background:#1a73e8;color:#ffffff;border:1px solid #1a73e8;border-radius:8px;padding:8px 13px;font-size:.92rem;font-weight:600;cursor:pointer;font-family:inherit}
 button.alt{background:#ffffff;color:#3c4043;border:1px solid #dadce0}
 .ctl{color:#3c4043;font-size:.88rem;display:flex;align-items:center;gap:4px}
 .ctl select{padding:4px 6px;border-radius:6px;font-family:inherit}
 .ctl input[type=range]{width:90px}
 #info{color:#5f6368;font-size:.82rem;font-family:'Hind Siliguri','Nirmala UI',sans-serif;line-height:1.2}
 .ansrow{display:none;gap:8px}
 .ansrow input{flex:1;padding:8px 12px;border-radius:8px;border:1px solid #dadce0;background:#ffffff;color:#202124;font-size:1rem}
 #fb{font-weight:bold;font-family:'Hind Siliguri','Nirmala UI',sans-serif;min-height:0}
 .wbox{padding:6px 0 10px 4px}
 .weq{font-size:24px;line-height:50px;color:#1a237e}
 .wgrp{display:inline-block;margin-right:2px;white-space:nowrap}
 .wgrp button{width:28px;height:28px;padding:0;border-radius:50%;font-size:18px;line-height:24px;background:#e8eaf6;color:#1a237e;border:1px solid #9fa8da;margin:0 3px}
 .wgrp b{display:inline-block;min-width:22px;text-align:center;color:#c62828}
 .wsep{padding:0 6px}
 .wtbl table{border-collapse:collapse;font-size:17px;margin-top:6px}
 .wtbl th,.wtbl td{border:1px solid #9aa5b1;padding:2px 14px;text-align:center;background:rgba(255,255,255,.85)}
 .wst{font-size:19px;font-weight:600;margin-top:6px}
 #page.scene{columns:auto;column-width:auto;column-count:1;display:flex;align-items:center;justify-content:center;padding:4px;background-image:none;background-color:#eef6ff}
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
</style></head><body>
<div id="page"></div>
<div id="cap" role="status" aria-live="polite"></div>
<div id="answerRow" class="ansrow"><label for="ans" class="sr-only">তোমার উত্তর</label><input id="ans" type="text" placeholder="তোমার উত্তর (একাধিক হলে কমা দিয়ে লেখো)"><button id="check">যাচাই করো</button></div>
<div id="fb" role="status" aria-live="polite"></div>
<div class="bar">
  <button class="alt" id="prev">⏮ আগের</button>
  <button id="toggle">▶ পাঠ শুরু করুন</button>
  <button class="alt" id="next">পরের ⏭</button>
  <button class="alt" id="huh">🤔 বুঝিনি</button>
  <label class="ctl">গতি
    <select id="spd"><option value="0.75">০.৭৫×</option><option value="1" selected>১×</option><option value="1.25">১.২৫×</option><option value="1.5">১.৫×</option><option value="2">২×</option></select>
  </label>
  <label class="ctl">🔊 <input id="vol" type="range" min="100" max="300" step="10" value="100"><span id="volv">১০০%</span></label>
  <label class="ctl"><input id="hold" type="checkbox"> প্রতি ধাপে থামো</label>
  <button class="alt" id="fs">⛶ পূর্ণ পর্দা</button>
</div>
<div id="info" role="status" aria-live="polite"></div>
<audio id="player"></audio>
<script>
const steps = __STEPS_JSON__;
const META = __META_JSON__;
const DIAGRAMS = __DIAGRAMS_JSON__;
const page = document.getElementById('page');
const capEl = document.getElementById('cap');
const infoEl = document.getElementById('info');
const toggle = document.getElementById('toggle');
const player = document.getElementById('player');
const ansRow = document.getElementById('answerRow');
const ans = document.getElementById('ans');
const fb = document.getElementById('fb');
const spd = document.getElementById('spd');
const vol = document.getElementById('vol');
const volv = document.getElementById('volv');
const holdEach = document.getElementById('hold');
const pen = document.createElement('span'); pen.className = 'pen';
let idx = 0, started = false, finished = false, inMore = false;
let boards = [], gcount = 0, curText = null, curGraph = null, scene = null;
let actx = null, gainNode = null;

function graphemes(s) {
  try { return Array.from(new Intl.Segmenter('bn', {granularity: 'grapheme'}).segment(s), x => x.segment); }
  catch (e) { return Array.from(s); }
}
function interp(g) {
  return function (x) {
    const xs = g.xs, ys = g.ys, n = xs.length;
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (xs[m] <= x) lo = m; else hi = m; }
    return ys[lo] + (x - xs[lo]) / (xs[hi] - xs[lo]) * (ys[hi] - ys[lo]);
  };
}
function fits() { return page.scrollWidth <= page.clientWidth + 2; }
function sameGroup(a, b) { return !!(a && b && a.graph && b.graph && a.graph.title && a.graph.title === b.graph.title); }
function clearPage() {
  boards.forEach(b => { try { JXG.JSXGraph.freeBoard(b); } catch (e) {} });
  boards = []; page.innerHTML = ''; curText = null; curGraph = null; page.classList.remove('scene'); scene = null;
  if (pen.parentNode) { pen.parentNode.removeChild(pen); }
}
function addTextBlock(step, typed) {
  const wrapEl = document.createElement('div');
  wrapEl.className = 'block' + (typed ? ' cur' : '');
  const handwritingText = typed && step.handwriting && typeof step.handwriting.text === 'string'
    ? step.handwriting.text : '';
  const useHandwriting = handwritingText.length > 0;
  const o = {lines: [], total: 0, last: -1, noteEl: null, wrapEl: wrapEl, canvas: null, handwritingText: handwritingText};
  (step.text || '').split('\n').forEach(t => {
    const el = document.createElement('div'); el.className = useHandwriting ? 'line sr-only' : 'line';
    const v = document.createElement('span');
    const h = document.createElement('span'); h.className = 'h';
    const g = graphemes(t);
    if (typed) { h.textContent = t; } else { v.textContent = t; }
    el.appendChild(v); el.appendChild(h); wrapEl.appendChild(el);
    o.lines.push({el: el, v: v, h: h, g: g}); o.total += g.length;
  });
  if (useHandwriting) {
    const canvas = document.createElement('canvas');
    canvas.className = 'handwriting-canvas';
    canvas.width = 800; canvas.height = 340;
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', handwritingText);
    wrapEl.insertBefore(canvas, wrapEl.firstChild);
    o.canvas = canvas;
  }
  if (step.note) {
    const n = document.createElement('div'); n.className = 'note'; n.textContent = '← ' + step.note;
    n.style.visibility = typed ? 'hidden' : 'visible';
    wrapEl.appendChild(n); o.noteEl = n;
  }
  page.appendChild(wrapEl);
  return o;
}
function buildBoard(id, g, o, isStatic) {
  const padY = (g.ymax - g.ymin) * 0.2 || 1, padX = (g.xmax - g.xmin) * 0.05 || 1;
  const board = JXG.JSXGraph.initBoard(id, {
    boundingbox: [g.xmin - padX, g.ymax + padY, g.xmax + padX, g.ymin - padY],
    axis: true, showCopyright: false, showNavigation: false, keepaspectratio: !!g.equal,
    pan: {enabled: false}, zoom: {enabled: false}
  });
  const bb = board.getBoundingBox();
  const W = bb[2] - bb[0], Hh = bb[1] - bb[3], lineH = Hh * 0.09;
  if (g.notes && g.notes.length) {
    g.notes.forEach((t, i) => {
      board.create('text', [bb[2] - W * 0.02, bb[1] - (i + 0.8) * lineH, t], {fontSize: 14, fixed: true, anchorX: 'right'});
    });
  } else if (g.title) {
    board.create('text', [g.xmin, g.ymax + padY * 0.6, g.title], {fontSize: 17, fixed: true});
  }
  const f = (g.xs && g.xs.length > 1) ? interp(g) : null;
  let crv = null;
  if (g.curve !== 'none' && f) {
    crv = board.create('curve',
      [t => t, f, g.xmin, g.curve === 'draw' ? (() => g.xmin + (g.xmax - g.xmin) * o.prog) : g.xmax],
      {strokeColor: '#0077cc', strokeWidth: 3});
  }
  (g.plotted || []).forEach((p, k) => {
    const hide = (k === g.newIdx) && !isStatic;
    const pt = board.create('point', [p.x, p.y], {name: p.label, size: 4, fixed: true, color: '#2e7d32', visible: !hide});
    if (hide) o.ex.push(pt);
  });
  (g.marksOld || []).forEach(p => {
    board.create('point', [p.x, p.y], {name: p.label, size: 5, fixed: true, color: '#e67e00'});
  });
  (g.marksNew || []).forEach(p => {
    const pt = board.create('point', [p.x, p.y], {name: p.label, size: 5, fixed: true, color: '#e67e00', visible: isStatic});
    if (!isStatic) o.ex.push(pt);
  });
  (g.arrows || []).forEach(a => {
    board.create('arrow', [a.from, a.to], {strokeColor: a.color || '#d32f2f', strokeWidth: 3});
    if (a.label) { board.create('text', [a.to[0], a.to[1], a.label], {fontSize: 15, fixed: true, strokeColor: a.color || '#d32f2f'}); }
  });
  if (g.ball && f) {
    board.create('point', [() => g.xmin + (g.xmax - g.xmin) * o.prog, () => f(g.xmin + (g.xmax - g.xmin) * o.prog)],
                 {name: '', size: 7, color: '#d32f2f', fixed: true});
  }
  if (g.proj) {
    const P = g.proj;
    const y0 = bb[1] - lineH * 1.2, x0 = bb[0] + W * 0.05;
    const sl = board.create('slider', [[x0, y0], [x0 + W * 0.3, y0], [0, P.theta, 90]], {name: 'θ', snapWidth: 1});
    const th = () => sl.Value() * Math.PI / 180;
    board.create('curve', [t => P.u * Math.cos(th()) * t, t => P.u * Math.sin(th()) * t - 0.5 * P.g * t * t, 0,
                           () => 2 * P.u * Math.sin(th()) / P.g], {strokeColor: '#0077cc', strokeWidth: 3});
    board.create('text', [x0, y0 - lineH * 1.2, () => 'θ = ' + sl.Value().toFixed(0) + '°  পাল্লা = ' +
      (P.u * P.u * Math.sin(2 * th()) / P.g).toFixed(2) + ' m  উচ্চতা = ' +
      (Math.pow(P.u * Math.sin(th()), 2) / (2 * P.g)).toFixed(2) + ' m'], {fontSize: 14, fixed: true});
  }
  if (g.explore && crv) {
    try {
      const mid = g.xs[Math.floor(g.xs.length / 2)];
      const gl = board.create('glider', [mid, f(mid), crv], {name: '', size: 6, color: '#d32f2f'});
      board.create('text', [g.xmin, g.ymax + padY * 0.15,
        () => 'x = ' + gl.X().toFixed(2) + ',  y = ' + gl.Y().toFixed(2)], {fontSize: 15, fixed: true});
    } catch (e) {}
  }
  return board;
}
function addGraphBlock(step, isStatic) {
  const div = document.createElement('div');
  div.className = 'gbox'; div.id = 'gb' + (gcount++);
  page.appendChild(div);
  const o = {prog: isStatic ? 1 : 0, ex: [], board: null, shown: isStatic, div: div};
  try {
    if (typeof JXG === 'undefined') { throw new Error('no JXG'); }
    o.board = buildBoard(div.id, step.graph, o, isStatic);
    boards.push(o.board);
  } catch (e) { div.textContent = '(গ্রাফ দেখানো যায়নি)'; }
  return o;
}
function addWidget(wd) {
  const box = document.createElement('div'); box.className = 'block wbox';
  const eq = document.createElement('div'); eq.className = 'weq';
  const tbl = document.createElement('div'); tbl.className = 'wtbl';
  const stt = document.createElement('div'); stt.className = 'wst';
  box.appendChild(eq); box.appendChild(tbl); box.appendChild(stt);
  page.appendChild(box);
  const co = wd.start.slice();
  const gcd = (a, b) => b ? gcd(b, a % b) : a;
  function counts(side) {
    const c = {};
    wd.species.forEach((s, i) => {
      if (s.side === side) { for (const e in s.atoms) { c[e] = (c[e] || 0) + s.atoms[e] * co[i]; } }
    });
    return c;
  }
  function draw() {
    eq.innerHTML = '';
    wd.species.forEach((s, i) => {
      if (i > 0) {
        const sep = document.createElement('span'); sep.className = 'wsep';
        sep.textContent = (s.side === 'R' && wd.species[i - 1].side === 'L') ? '→' : '+';
        eq.appendChild(sep);
      }
      const grp = document.createElement('span'); grp.className = 'wgrp';
      const mb = document.createElement('button'); mb.textContent = '−';
      mb.onclick = () => { if (co[i] > 1) { co[i]--; draw(); } };
      const num = document.createElement('b'); num.textContent = co[i];
      const pb = document.createElement('button'); pb.textContent = '+';
      pb.onclick = () => { if (co[i] < 12) { co[i]++; draw(); } };
      const f = document.createElement('span'); f.textContent = s.f;
      grp.appendChild(mb); grp.appendChild(num); grp.appendChild(pb); grp.appendChild(f);
      eq.appendChild(grp);
    });
    const L = counts('L'), R = counts('R');
    let ok = true;
    const table = document.createElement('table');
    const header = document.createElement('tr');
    ['মৌল', 'বাম পাশ', 'ডান পাশ', ''].forEach(label => {
      const cell = document.createElement('th');
      cell.textContent = label;
      header.appendChild(cell);
    });
    table.appendChild(header);
    wd.elements.forEach(e => {
      const l = L[e] || 0, r = R[e] || 0, same = (l === r);
      if (!same) { ok = false; }
      const row = document.createElement('tr');
      [e, l, r, same ? '✓' : '✗'].forEach((value, index) => {
        const cell = document.createElement('td');
        cell.textContent = String(value);
        if (index === 3) { cell.style.color = same ? '#2e7d32' : '#c62828'; }
        row.appendChild(cell);
      });
      table.appendChild(row);
    });
    tbl.replaceChildren(table);
    const g = co.reduce((a, b) => gcd(a, b));
    if (ok && g === 1) { stt.style.color = '#2e7d32'; stt.textContent = 'সুষম হয়েছে! সবচেয়ে ছোট পূর্ণসংখ্যায় সমতা করা হয়েছে।'; }
    else if (ok) { stt.style.color = '#e65100'; stt.textContent = 'পরমাণু মিলেছে, কিন্তু আরও ছোট সংখ্যায় লেখা যায়। সবগুলো সহগকে ' + g + ' দিয়ে ভাগ করো।'; }
    else { stt.style.color = '#c62828'; stt.textContent = 'এখনো মেলেনি। লাল ✗ দেখে সহগ বদলাও।'; }
  }
  draw();
}
const DNS = 'http://www.w3.org/2000/svg';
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
  heart: (g, s) => {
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
      const ia = spec.nodes.indexOf(A), ib = spec.nodes.indexOf(B), N2 = spec.nodes.length;
      const df = Math.abs(ia - ib);
      const adjacent = (df === 1 || df === N2 - 1);
      const recip = spec.edges.some(o => o.from === e.to && o.to === e.from);
      if (adjacent && !recip) {
        const ox = mid.x - 400, oy = mid.y - 255, ol = Math.hypot(ox, oy) || 1;
        c = {x: mid.x + ox / ol * len * .28, y: mid.y + oy / ol * len * .28};
      } else {
        c = {x: mid.x + (-dy / len) * len * .22, y: mid.y + (dx / len) * len * .22};
      }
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
  if (st.diagram) { return; }
  if (st.graph) { if (sameGroup(st, steps[k + 1])) { return; } addGraphBlock(st, true); }
  else { addTextBlock(st, false); }
}
function addCurrentStatic(s) {
  if (s.diagram) { return; }
  if (s.widget) { addTextBlock(s, false); addWidget(s.widget); }
  else if (s.graph) { addGraphBlock(s, true); }
  else { addTextBlock(s, false); }
}
function addCurrent(s) {
  if (s.diagram) { showScene(s); return; }
  if (s.widget) { addTextBlock(s, false); addWidget(s.widget); }
  else if (s.graph) { curGraph = addGraphBlock(s, false); }
  else { curText = addTextBlock(s, true); }
}
function measure(s) {
  try {
    const bin = atob(s.audio);
    const buf = new Uint8Array(bin.length);
    for (let k = 0; k < bin.length; k++) buf[k] = bin.charCodeAt(k);
    const AC = window.AudioContext || window.webkitAudioContext;
    const ac = new AC();
    ac.decodeAudioData(buf.buffer).then(d => { s.dur = d.duration; ac.close(); }).catch(() => {});
  } catch (e) {}
}
function setSpeed(r) { player.defaultPlaybackRate = r; player.playbackRate = r; }
function audioDataUrl(item) {
  const allowed = ['audio/mpeg', 'audio/wav', 'audio/ogg'];
  const mime = allowed.includes(item.audio_mime) ? item.audio_mime : 'audio/mpeg';
  return 'data:' + mime + ';base64,' + item.audio;
}
function ensureGain() {
  if (gainNode) { return; }
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    actx = new AC();
    const src = actx.createMediaElementSource(player);
    gainNode = actx.createGain();
    src.connect(gainNode); gainNode.connect(actx.destination);
  } catch (e) { gainNode = null; }
}
function applyVol() {
  const v = vol.value / 100;
  volv.textContent = String(vol.value).replace(/[0-9]/g, d => '০১২৩৪৫৬৭৮৯'[d]) + '%';
  if (gainNode) { gainNode.gain.value = v; player.volume = 1; if (actx && actx.state === 'suspended') { actx.resume(); } }
  else { player.volume = Math.min(1, v); }
}
function load(i, autoplay) {
  idx = Math.max(0, Math.min(steps.length - 1, i));
  inMore = false;
  const s = steps[idx];
  const keepScene = !!(s.diagram && scene && scene.id === s.diagram && page.classList.contains('scene'));
  if (!keepScene) { clearPage(); }
  for (let k = 0; k < idx && !s.diagram; k++) {
    const before = page.childElementCount;
    addStaticBlock(steps[k], k);
    if (page.childElementCount > before && !fits()) { clearPage(); addStaticBlock(steps[k], k); }
  }
  if (keepScene) { sceneFocus(s.focus || 0); } else { addCurrent(s); }
  if (!s.diagram && !fits()) { clearPage(); addCurrent(s); }
  capEl.textContent = s.say;
  infoEl.textContent = META + ' • ধাপ ' + (idx + 1) + ' / ' + steps.length + (s.audio ? '' : ' • এই ধাপের কণ্ঠ তৈরি হয়নি, "পরের" চাপুন');
  if (s.hold) { infoEl.textContent += s.graph ? (s.graph.proj ? ' • স্লাইডার টেনে কোণ বদলাও' : ' • লাল বিন্দুটা টেনে দেখুন') : ' • নিজে করে দেখো, তারপর "পরের" চাপো'; }
  ansRow.style.display = s.answers ? 'flex' : 'none'; fb.textContent = ''; ans.value = '';
  if (s.audio) {
    player.src = audioDataUrl(s); if (!s.dur) { measure(s); }
    setSpeed(parseFloat(spd.value));
    if (autoplay) { player.play().catch(() => {}); }
  } else {
    player.removeAttribute('src');
    player.load();
  }
}
function go(i) { started = true; finished = false; load(i, true); }
function showMore(m) {
  inMore = true;
  const add = () => {
    const b = document.createElement('div'); b.className = 'block more';
    (m.lines || []).forEach(t => { const el = document.createElement('div'); el.className = 'line'; el.textContent = t; b.appendChild(el); });
    const tag = document.createElement('div'); tag.className = 'note'; tag.textContent = '← আরও সহজ করে';
    b.appendChild(tag); page.appendChild(b);
  };
  add();
  if (!fits()) { const s = steps[idx]; clearPage(); addCurrentStatic(s); add(); }
  capEl.textContent = m.say;
  if (m.audio) {
    player.src = audioDataUrl(m); setSpeed(parseFloat(spd.value));
    player.play().catch(() => {});
  }
}

player.addEventListener('ended', () => {
  if (inMore) { return; }
  const s = steps[idx];
  if ((s.hold || holdEach.checked) && idx < steps.length - 1) {
    if (!s.hold) { infoEl.textContent = META + ' • ধাপ ' + (idx + 1) + ' / ' + steps.length + ' • পরের ধাপে যেতে "পরের" চাপো'; }
    return;
  }
  if (idx < steps.length - 1) { go(idx + 1); } else { finished = true; }
});
toggle.onclick = () => {
  if (vol.value > 100) { ensureGain(); applyVol(); }
  if (!started || finished) { go(0); return; }
  if (player.paused) { player.play().catch(() => {}); } else { player.pause(); }
};
document.getElementById('prev').onclick = () => go(idx - 1);
document.getElementById('next').onclick = () => go(idx + 1);
document.getElementById('huh').onclick = () => {
  const s = steps[idx];
  started = true;
  if (s.more) { showMore(s.more); return; }
  spd.value = '0.75'; setSpeed(0.75);
  capEl.textContent = s.say;
  infoEl.textContent = 'ধীরে আবার বলছি। এই ধাপের আরও ভাঙা ব্যাখ্যা এখনো লেখা নেই, দরকার হলে "আগের" চেপে আগের ধাপ দেখো।';
  if (s.audio) { player.currentTime = 0; player.play().catch(() => {}); }
};
spd.onchange = () => setSpeed(parseFloat(spd.value));
vol.oninput = () => { if (vol.value > 100) { ensureGain(); } applyVol(); };
document.getElementById('fs').onclick = () => {
  try {
    if (document.fullscreenElement) { document.exitFullscreen(); return; }
    const p = document.documentElement.requestFullscreen ? document.documentElement.requestFullscreen() : Promise.reject();
    p.catch(() => { infoEl.textContent = 'এখানে পূর্ণ পর্দা চালু হয়নি। ব্রাউজারের F11 চাপো।'; });
  } catch (e) { infoEl.textContent = 'এখানে পূর্ণ পর্দা চালু হয়নি। ব্রাউজারের F11 চাপো।'; }
};

function parseNum(t) {
  t = String(t).trim().replace(/−/g, '-').replace(/[০-৯]/g, d => '০১২৩৪৫৬৭৮৯'.indexOf(d));
  const m = t.match(/^(-?\d+(?:\.\d+)?)\s*\/\s*(-?\d+(?:\.\d+)?)$/);
  if (m) { return parseFloat(m[1]) / parseFloat(m[2]); }
  const v = Number(t);
  return (t !== '' && isFinite(v)) ? v : NaN;
}
document.getElementById('check').onclick = () => {
  const s = steps[idx];
  if (!s.answers) { return; }
  const want = s.answers.map(parseNum).sort((a, b) => a - b);
  const got = ans.value.replace(/x\s*=/gi, '').split(/[,;]|অথবা|আর/).map(parseNum).filter(v => !isNaN(v)).sort((a, b) => a - b);
  if (!got.length) { fb.style.color = '#ffc107'; fb.textContent = 'আগে একটা উত্তর লেখো।'; return; }
  const ok = got.length === want.length && got.every((v, i) => Math.abs(v - want[i]) < 1e-6);
  fb.style.color = ok ? '#00d4aa' : '#ff8a80';
  fb.textContent = ok ? 'ঠিক আছে! সুন্দর হয়েছে। এবার পরের ধাপে গিয়ে উত্তরটা মিলিয়ে নাও।' : 'এখনো মেলেনি। আরেকবার ধাপে ধাপে চেষ্টা করো।';
};

function render() {
  renderFrame = null;
  const s = steps[idx];
  let progress = 0;
  if (!s.audio || inMore) { progress = 1; }
  else { const d = s.dur || player.duration; if (d > 0) { progress = Math.min(1, Math.max(0, player.currentTime / (d * 0.9))); } }

  if (curText) {
    const n = Math.floor(progress * curText.total);
    if (n !== curText.last) {
      curText.last = n;
      let rem = n, penLine = null;
      curText.lines.forEach(L => {
        const take = Math.min(L.g.length, Math.max(0, rem));
        L.v.textContent = L.g.slice(0, take).join('');
        L.h.textContent = L.g.slice(take).join('');
        if (take > 0) { penLine = L; }
        rem -= L.g.length;
      });
      if (s.audio && !player.paused && !inMore && progress < 1 && penLine) { penLine.el.insertBefore(pen, penLine.h); }
      else if (pen.parentNode) { pen.parentNode.removeChild(pen); }
    }
    if (curText.noteEl && progress > 0.25) { curText.noteEl.style.visibility = 'visible'; }
    if (curText.canvas) {
      const canvas = curText.canvas, ctx = canvas.getContext('2d');
      const chars = graphemes(curText.handwritingText);
      const visible = Math.floor(progress * chars.length);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#1a1a1a'; ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.font = "bold 30px 'Nirmala UI', 'Hind Siliguri', sans-serif";
      ctx.fillStyle = '#ffffff'; ctx.textBaseline = 'middle';
      let x = 48, y = 72;
      for (let i = 0; i < visible; i++) {
        const ch = chars[i];
        if (ch === '\n' || x + ctx.measureText(ch).width > canvas.width - 48) {
          x = 48; y += 52;
        }
        if (y > canvas.height - 28) { break; }
        ctx.fillText(ch, x, y);
        x += ctx.measureText(ch).width;
      }
      if (visible > 0 && visible < chars.length && !player.paused) {
        ctx.beginPath(); ctx.arc(Math.min(x + 7, canvas.width - 24), y, 7, 0, Math.PI * 2);
        ctx.fillStyle = '#ffc107'; ctx.fill();
      }
    }
  }
  if (curGraph && curGraph.board) {
    curGraph.prog = progress;
    curGraph.board.update();
    if (progress >= 0.55 && !curGraph.shown) {
      curGraph.shown = true;
      curGraph.ex.forEach(e => e.setAttribute({visible: true}));
    }
  }
  toggle.textContent = finished ? '🔄 আবার শুরু' : (!started ? '▶ পাঠ শুরু করুন' : (player.paused ? '▶ চালান' : '⏸ থামান'));
  if (!player.paused && !document.hidden) { scheduleRender(); }
}
let renderFrame = null;
function scheduleRender() {
  if (renderFrame === null && !player.paused && !document.hidden) {
    renderFrame = requestAnimationFrame(render);
  }
}
function refreshRender() {
  if (renderFrame !== null) {
    cancelAnimationFrame(renderFrame);
    renderFrame = null;
  }
  render();
}
['play', 'playing', 'timeupdate', 'seeked', 'loadedmetadata', 'ratechange', 'pause', 'ended'].forEach(eventName => {
  player.addEventListener(eventName, refreshRender);
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    if (renderFrame !== null) { cancelAnimationFrame(renderFrame); renderFrame = null; }
  } else {
    refreshRender();
  }
});
player.addEventListener('error', () => {
  infoEl.textContent = 'এই ধাপের অডিও চালানো যায়নি। আবার চেষ্টা করো অথবা পরের ধাপে যাও।';
});
load(0, false);
refreshRender();
</script></body></html>"""

    @classmethod
    def generate_html(cls, items, meta="", diagrams=None):
        if not isinstance(items, list) or not items or len(items) > 200:
            raise ValueError("lesson player expects 1 to 200 step objects")
        if any(not isinstance(item, dict) for item in items):
            raise ValueError("each lesson player step must be an object")
        if any(len(str(item.get("say", ""))) > 5000 or len(str(item.get("text", ""))) > 10000 for item in items):
            raise ValueError("lesson player step text exceeds the supported limit")
        if diagrams is not None and not isinstance(diagrams, dict):
            raise ValueError("diagrams must be an object")
        data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
        m = json.dumps(str(meta), ensure_ascii=False).replace("</", "<\\/")
        dj = json.dumps(diagrams or {}, ensure_ascii=False).replace("</", "<\\/")
        return cls.TEMPLATE.replace("__STEPS_JSON__", data).replace("__META_JSON__", m).replace("__DIAGRAMS_JSON__", dj)



