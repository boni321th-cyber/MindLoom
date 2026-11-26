import json

class LessonPlayer:
    """Notebook-style player. One growing page; audio.currentTime is the only clock."""

    TEMPLATE = r"""<!DOCTYPE html>
<html lang="bn"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Atma:wght@400;600&family=Hind+Siliguri:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsxgraph@1.14.0/distrib/jsxgraph.css">
<script src="https://cdn.jsdelivr.net/npm/jsxgraph@1.14.0/distrib/jsxgraphcore.js" charset="UTF-8"></script>
<style>
 *{box-sizing:border-box;margin:0;padding:0}
 html,body{height:100%}
 body{background:#2b2b2e;font-family:'Atma','Hind Siliguri','Nirmala UI','Segoe UI',sans-serif;color:#222;display:flex;flex-direction:column;padding:8px;gap:8px}
 #page{flex:1;min-height:0;overflow-y:auto;background-color:#fffdf5;border-radius:10px;border:2px solid #cfc9b8;padding:0 24px 60px 72px;
   background-image:linear-gradient(to right,transparent 54px,#e57373 54px,#e57373 56px,transparent 56px),repeating-linear-gradient(to bottom,transparent 0,transparent 35px,#b7d3ee 35px,#b7d3ee 36px);
   background-attachment:local}
 .block.cur{background:rgba(255,235,59,.16)}
 .line{font-size:26px;line-height:36px;min-height:36px;color:#1a237e;white-space:pre-wrap;word-break:break-word}
 .note{font-size:20px;line-height:36px;color:#c62828;padding-left:14px}
 .gbox{width:100%;height:360px;background:rgba(255,255,255,.88);border:1px dashed #9aa5b1;border-radius:6px}
 .pen{display:inline-block;width:10px;height:10px;background:#ffb300;border-radius:50%;margin-left:5px;vertical-align:middle}
 #cap{background:#1f2933;color:#fff;border-left:4px solid #00d4aa;padding:10px 14px;border-radius:6px;font-size:1.05rem;line-height:1.5;min-height:46px;font-family:'Hind Siliguri','Nirmala UI',sans-serif}
 .bar{display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap}
 button{background:#00d4aa;color:#0f111a;border:0;border-radius:8px;padding:9px 14px;font-size:1rem;font-weight:bold;cursor:pointer;font-family:inherit}
 button.alt{background:#3a3d4a;color:#fff}
 #info{color:#cfd3da;font-size:.92rem;font-family:'Hind Siliguri','Nirmala UI',sans-serif}
 .ansrow{display:none;gap:8px}
 .ansrow input{flex:1;padding:9px 12px;border-radius:8px;border:2px solid #00d4aa;background:#1a1a1a;color:#fff;font-size:1rem}
 #fb{min-height:1.2em;font-weight:bold;font-family:'Hind Siliguri','Nirmala UI',sans-serif}
 .wbox{padding:6px 0 10px 14px}
 .weq{font-size:26px;line-height:52px;color:#1a237e}
 .wgrp{display:inline-block;margin-right:2px;white-space:nowrap}
 .wgrp button{width:30px;height:30px;padding:0;border-radius:50%;font-size:20px;line-height:26px;background:#e8eaf6;color:#1a237e;border:1px solid #9fa8da;margin:0 3px}
 .wgrp b{display:inline-block;min-width:24px;text-align:center;color:#c62828}
 .wsep{padding:0 8px}
 .wtbl table{border-collapse:collapse;font-size:18px;margin-top:6px}
 .wtbl th,.wtbl td{border:1px solid #9aa5b1;padding:2px 16px;text-align:center;background:rgba(255,255,255,.85)}
 .wst{font-size:20px;font-weight:600;margin-top:8px}
</style></head><body>
<div id="page"></div>
<div id="cap"></div>
<div id="answerRow" class="ansrow"><input id="ans" type="text" placeholder="তোমার উত্তর (একাধিক হলে কমা দিয়ে লেখো)"><button id="check">যাচাই করো</button></div>
<div id="fb"></div>
<div class="bar">
  <button class="alt" id="prev">⏮ আগের</button>
  <button id="toggle">▶ পাঠ শুরু করুন</button>
  <button class="alt" id="next">পরের ⏭</button>
  <button class="alt" id="fs">⛶ পূর্ণ পর্দা</button>
</div>
<div id="info"></div>
<audio id="player"></audio>
<script>
const steps = __STEPS_JSON__;
const page = document.getElementById('page');
const capEl = document.getElementById('cap');
const infoEl = document.getElementById('info');
const toggle = document.getElementById('toggle');
const player = document.getElementById('player');
const ansRow = document.getElementById('answerRow');
const ans = document.getElementById('ans');
const fb = document.getElementById('fb');
const pen = document.createElement('span'); pen.className = 'pen';
let idx = 0, started = false, finished = false;
let boards = [], gcount = 0, curText = null, curGraph = null;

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
function sameGroup(a, b) { return !!(a && b && a.graph && b.graph && a.graph.title && a.graph.title === b.graph.title); }
function clearPage() {
  boards.forEach(b => { try { JXG.JSXGraph.freeBoard(b); } catch (e) {} });
  boards = []; page.innerHTML = ''; curText = null; curGraph = null;
}
function addTextBlock(step, isStatic) {
  const wrapEl = document.createElement('div');
  wrapEl.className = 'block' + (isStatic ? '' : ' cur');
  const o = {lines: [], total: 0, last: -1, noteEl: null, wrapEl: wrapEl};
  (step.text || '').split('\n').forEach(t => {
    const el = document.createElement('div'); el.className = 'line';
    const g = graphemes(t);
    o.lines.push({el: el, g: g}); o.total += g.length;
    el.textContent = isStatic ? t : '';
    wrapEl.appendChild(el);
  });
  if (step.note) {
    const n = document.createElement('div'); n.className = 'note'; n.textContent = '← ' + step.note;
    n.style.display = isStatic ? 'block' : 'none';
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
      board.create('text', [bb[2] - W * 0.02, bb[1] - (i + 0.8) * lineH, t], {fontSize: 15, fixed: true, anchorX: 'right'});
    });
  } else if (g.title) {
    board.create('text', [g.xmin, g.ymax + padY * 0.6, g.title], {fontSize: 18, fixed: true});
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
    if (a.label) { board.create('text', [a.to[0], a.to[1], a.label], {fontSize: 16, fixed: true, strokeColor: a.color || '#d32f2f'}); }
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
    board.create('text', [x0, y0 - lineH * 1.2, () => 'θ = ' + sl.Value().toFixed(0) + '°   পাল্লা = ' +
      (P.u * P.u * Math.sin(2 * th()) / P.g).toFixed(2) + ' m   সর্বোচ্চ উচ্চতা = ' +
      (Math.pow(P.u * Math.sin(th()), 2) / (2 * P.g)).toFixed(2) + ' m'], {fontSize: 15, fixed: true});
  }
  if (g.explore && crv) {
    try {
      const mid = g.xs[Math.floor(g.xs.length / 2)];
      const gl = board.create('glider', [mid, f(mid), crv], {name: '', size: 6, color: '#d32f2f'});
      board.create('text', [g.xmin, g.ymax + padY * 0.15,
        () => 'x = ' + gl.X().toFixed(2) + ',  y = ' + gl.Y().toFixed(2)], {fontSize: 16, fixed: true});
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
  const box = document.createElement('div'); box.className = 'wbox';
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
    let html = '<table><tr><th>মৌল</th><th>বাম পাশ</th><th>ডান পাশ</th><th></th></tr>';
    wd.elements.forEach(e => {
      const l = L[e] || 0, r = R[e] || 0, same = (l === r);
      if (!same) { ok = false; }
      html += '<tr><td>' + e + '</td><td>' + l + '</td><td>' + r + '</td><td style="color:' + (same ? '#2e7d32' : '#c62828') + '">' + (same ? '✓' : '✗') + '</td></tr>';
    });
    tbl.innerHTML = html + '</table>';
    const g = co.reduce((a, b) => gcd(a, b));
    if (ok && g === 1) { stt.style.color = '#2e7d32'; stt.textContent = 'সুষম হয়েছে! সবচেয়ে ছোট পূর্ণসংখ্যায় সমতা করা হয়েছে।'; }
    else if (ok) { stt.style.color = '#e65100'; stt.textContent = 'পরমাণু মিলেছে, কিন্তু আরও ছোট সংখ্যায় লেখা যায়। সবগুলো সহগকে ' + g + ' দিয়ে ভাগ করো।'; }
    else { stt.style.color = '#c62828'; stt.textContent = 'এখনো মেলেনি। লাল ✗ দেখে সহগ বদলাও।'; }
  }
  draw();
  box.scrollIntoView({block: 'nearest'});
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
function load(i, autoplay) {
  idx = Math.max(0, Math.min(steps.length - 1, i));
  const s = steps[idx];
  const keep = page.scrollTop;
  clearPage();
  for (let k = 0; k < idx; k++) {
    const st = steps[k];
    if (st.graph) { if (!sameGroup(st, steps[k + 1])) { addGraphBlock(st, true); } }
    else { addTextBlock(st, true); }
  }
  if (s.widget) { addTextBlock(s, true); addWidget(s.widget); }
  else if (s.graph) { curGraph = addGraphBlock(s, false); } else { curText = addTextBlock(s, false); }
  page.scrollTop = keep;
  if (page.lastElementChild) { page.lastElementChild.scrollIntoView({block: 'nearest'}); }
  capEl.textContent = s.say;
  infoEl.textContent = 'ধাপ ' + (idx + 1) + ' / ' + steps.length + (s.audio ? '' : ' • এই ধাপের কণ্ঠ তৈরি হয়নি, "পরের" চাপুন');
  if (s.hold) { infoEl.textContent += s.graph ? (s.graph.proj ? ' • স্লাইডার টেনে কোণ বদলাও' : ' • লাল বিন্দুটা টেনে দেখুন') : ' • নিজে করে দেখো, তারপর "পরের" চাপো'; }
  ansRow.style.display = s.answers ? 'flex' : 'none'; fb.textContent = ''; ans.value = '';
  if (s.audio) {
    player.src = 'data:audio/mp3;base64,' + s.audio; if (!s.dur) { measure(s); }
    if (autoplay) player.play().catch(() => {});
  } else {
    player.removeAttribute('src');
    player.load();
  }
}
function go(i) { started = true; finished = false; load(i, true); }

player.addEventListener('ended', () => {
  const s = steps[idx];
  if (s.hold && idx < steps.length - 1) { return; }
  if (idx < steps.length - 1) { go(idx + 1); } else { finished = true; }
});
toggle.onclick = () => {
  if (!started || finished) { go(0); return; }
  if (player.paused) { player.play().catch(() => {}); } else { player.pause(); }
};
document.getElementById('prev').onclick = () => go(idx - 1);
document.getElementById('next').onclick = () => go(idx + 1);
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
  const s = steps[idx];
  let progress = 0;
  if (!s.audio) { progress = 1; }
  else { const d = s.dur || player.duration; if (d > 0) { progress = Math.min(1, Math.max(0, player.currentTime / (d * 0.9))); } }

  if (curText) {
    const n = Math.floor(progress * curText.total);
    if (n !== curText.last) {
      curText.last = n;
      let rem = n, penLine = null;
      curText.lines.forEach(L => {
        const take = Math.min(L.g.length, Math.max(0, rem));
        L.el.textContent = L.g.slice(0, take).join('');
        if (take > 0) { penLine = L.el; }
        rem -= L.g.length;
      });
      if (s.audio && !player.paused && progress < 1 && penLine) { penLine.appendChild(pen); }
      else if (pen.parentNode) { pen.parentNode.removeChild(pen); }
    }
    if (curText.noteEl && progress > 0.25) { curText.noteEl.style.display = 'block'; }
    const r = curText.wrapEl.getBoundingClientRect(), pr = page.getBoundingClientRect();
    if (r.bottom > pr.bottom - 12) { page.scrollTop += r.bottom - pr.bottom + 40; }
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
  requestAnimationFrame(render);
}
load(0, false);
requestAnimationFrame(render);
</script></body></html>"""

    @classmethod
    def generate_html(cls, items):
        data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
        return cls.TEMPLATE.replace("__STEPS_JSON__", data)
