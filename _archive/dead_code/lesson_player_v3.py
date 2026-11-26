import json

class LessonPlayer:
    """One component plays the whole lesson. audio.currentTime is the only clock."""

    TEMPLATE = r"""<!DOCTYPE html>
<html lang="bn"><head><meta charset="UTF-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/jsxgraph@1.14.0/distrib/jsxgraph.css">
<script src="https://cdn.jsdelivr.net/npm/jsxgraph@1.14.0/distrib/jsxgraphcore.js" charset="UTF-8"></script>
<style>
 *{box-sizing:border-box;margin:0;padding:0}
 body{background:#141416;font-family:'Nirmala UI','Segoe UI',sans-serif;color:#fff;padding:10px}
 .wrap{max-width:820px;margin:0 auto;display:flex;flex-direction:column;gap:12px}
 canvas{display:block;width:100%;height:auto;aspect-ratio:800/320;background:#1a1a1a;border:2px solid #00d4aa;border-radius:10px}
 #jxgbox{display:none;width:100%;height:320px;border:2px solid #00d4aa;border-radius:10px;background:#ffffff}
 .say{background:rgba(255,255,255,.05);border-left:4px solid #00d4aa;padding:12px 16px;border-radius:6px;font-size:1.1rem;line-height:1.6;min-height:60px}
 .bar{display:flex;gap:8px;align-items:center;justify-content:space-between}
 button{background:#00d4aa;color:#0f111a;border:0;border-radius:8px;padding:10px 16px;font-size:1rem;font-weight:bold;cursor:pointer}
 button.alt{background:#2a2d3a;color:#fff}
 #info{opacity:.8;font-size:.95rem}
 .ansrow{display:none;gap:8px}
 .ansrow input{flex:1;padding:10px 12px;border-radius:8px;border:2px solid #00d4aa;background:#1a1a1a;color:#fff;font-size:1rem}
 #fb{min-height:1.2em;font-weight:bold}
</style></head><body>
<div class="wrap">
 <canvas id="board" width="800" height="320"></canvas>
 <div id="jxgbox" class="jxgbox"></div>
 <div class="say" id="say"></div>
 <div class="bar">
  <button class="alt" id="prev">⏮ আগের</button>
  <button id="toggle">▶ পাঠ শুরু করুন</button>
  <button class="alt" id="next">পরের ⏭</button>
 </div>
 <div id="answerRow" class="ansrow"><input id="ans" type="text" placeholder="তোমার উত্তর (একাধিক হলে কমা দিয়ে লেখো)"><button id="check">যাচাই করো</button></div>
 <div id="fb"></div>
 <div id="info"></div>
 <audio id="player"></audio>
</div>
<script>
const steps = __STEPS_JSON__;
const canvas = document.getElementById('board');
const ctx = canvas.getContext('2d');
const jx = document.getElementById('jxgbox');
const player = document.getElementById('player');
const sayEl = document.getElementById('say');
const infoEl = document.getElementById('info');
const toggle = document.getElementById('toggle');
const FONT = "bold 32px 'Nirmala UI', sans-serif";
let idx = 0, started = false, finished = false, lines = [], totalChars = 0, prevLines = [];
let board = null, curve = null, prog = 0, shown = false, extras = [], useGraph = false;

function graphemes(s) {
  try { return Array.from(new Intl.Segmenter('bn', {granularity: 'grapheme'}).segment(s), x => x.segment); }
  catch (e) { return Array.from(s); }
}
function wrap(text) {
  ctx.font = FONT;
  const out = [];
  for (const raw of (text || '').split('\n')) {
    let cur = '';
    for (const w of raw.split(' ')) {
      const t = cur ? cur + ' ' + w : w;
      if (cur && ctx.measureText(t).width > 680) { out.push(cur); cur = w; } else { cur = t; }
    }
    out.push(cur);
  }
  return out.map(graphemes);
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
function clearBoard() {
  if (board) { try { JXG.JSXGraph.freeBoard(board); } catch (e) {} }
  board = null; curve = null; extras = [];
}
function showGraph(g) {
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
const ansRow = document.getElementById('answerRow');
const ans = document.getElementById('ans');
const fb = document.getElementById('fb');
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
  sayEl.textContent = s.say;
  infoEl.textContent = 'ধাপ ' + (idx + 1) + ' / ' + steps.length + (s.audio ? '' : ' • এই ধাপের কণ্ঠ তৈরি হয়নি, "পরের" চাপুন');
  if (s.hold) { infoEl.textContent += s.graph ? (s.graph.proj ? ' • স্লাইডার টেনে কোণ বদলাও' : ' • লাল বিন্দুটা টেনে দেখুন') : ' • নিজে করে দেখো, তারপর "পরের" চাপো'; }
  lines = wrap(s.text); prevLines = s.prev ? wrap(s.prev) : [];
  ansRow.style.display = s.answers ? 'flex' : 'none'; fb.textContent = ''; ans.value = '';
  totalChars = lines.reduce((a, l) => a + l.length, 0);
  useGraph = false;
  if (s.graph && typeof JXG !== 'undefined') {
    try { showGraph(s.graph); useGraph = true; } catch (e) { clearBoard(); }
  }
  if (!useGraph) { jx.style.display = 'none'; canvas.style.display = 'block'; clearBoard(); }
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

function render() {
  const s = steps[idx];
  let progress = 0;
  if (!s.audio) { progress = 1; }
  else { const d = s.dur || player.duration; if (d > 0) { progress = Math.min(1, Math.max(0, player.currentTime / (d * 0.9))); } }

  if (useGraph && board) {
    prog = progress;
    board.update();
    if (progress >= 0.55 && !shown) {
      shown = true;
      extras.forEach(e => e.setAttribute({visible: true}));
    }
  } else {
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    let remaining = Math.floor(progress * totalChars);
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
