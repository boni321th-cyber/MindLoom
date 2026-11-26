import json

class LessonPlayer:
    """One component plays the whole lesson. audio.currentTime is the only clock."""

    TEMPLATE = r"""<!DOCTYPE html>
<html lang="bn"><head><meta charset="UTF-8">
<style>
 *{box-sizing:border-box;margin:0;padding:0}
 body{background:#141416;font-family:'Nirmala UI','Segoe UI',sans-serif;color:#fff;padding:10px}
 .wrap{max-width:820px;margin:0 auto;display:flex;flex-direction:column;gap:12px}
 canvas{display:block;width:100%;height:auto;aspect-ratio:800/320;background:#1a1a1a;border:2px solid #00d4aa;border-radius:10px}
 .say{background:rgba(255,255,255,.05);border-left:4px solid #00d4aa;padding:12px 16px;border-radius:6px;font-size:1.1rem;line-height:1.6;min-height:60px}
 .bar{display:flex;gap:8px;align-items:center;justify-content:space-between}
 button{background:#00d4aa;color:#0f111a;border:0;border-radius:8px;padding:10px 16px;font-size:1rem;font-weight:bold;cursor:pointer}
 button.alt{background:#2a2d3a;color:#fff}
 #info{opacity:.8;font-size:.95rem}
</style></head><body>
<div class="wrap">
 <canvas id="board" width="800" height="320"></canvas>
 <div class="say" id="say"></div>
 <div class="bar">
  <button class="alt" id="prev">⏮ আগের</button>
  <button id="toggle">▶ পাঠ শুরু করুন</button>
  <button class="alt" id="next">পরের ⏭</button>
 </div>
 <div id="info"></div>
 <audio id="player"></audio>
</div>
<script>
const steps = __STEPS_JSON__;
const canvas = document.getElementById('board');
const ctx = canvas.getContext('2d');
const player = document.getElementById('player');
const sayEl = document.getElementById('say');
const infoEl = document.getElementById('info');
const toggle = document.getElementById('toggle');
const FONT = "bold 32px 'Nirmala UI', sans-serif";
let idx = 0, started = false, finished = false, lines = [], totalChars = 0;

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
function load(i, autoplay) {
  idx = Math.max(0, Math.min(steps.length - 1, i));
  const s = steps[idx];
  sayEl.textContent = s.say;
  infoEl.textContent = 'ধাপ ' + (idx + 1) + ' / ' + steps.length + (s.audio ? '' : ' • এই ধাপের কণ্ঠ তৈরি হয়নি, "পরের" চাপুন');
  lines = wrap(s.text);
  totalChars = lines.reduce((a, l) => a + l.length, 0);
  if (s.audio) {
    player.src = 'data:audio/mp3;base64,' + s.audio; if (!s.dur) { measure(s); }
    if (autoplay) player.play().catch(() => {});
  } else {
    player.removeAttribute('src');
    player.load();
  }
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
function go(i) { started = true; finished = false; load(i, true); }

player.addEventListener('ended', () => {
  if (idx < steps.length - 1) { go(idx + 1); } else { finished = true; }
});
toggle.onclick = () => {
  if (!started || finished) { go(0); return; }
  if (player.paused) { player.play().catch(() => {}); } else { player.pause(); }
};
document.getElementById('prev').onclick = () => go(idx - 1);
document.getElementById('next').onclick = () => go(idx + 1);

function render() {
  ctx.fillStyle = '#1a1a1a';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const s = steps[idx];
  let progress = 0;
  if (!s.audio) { progress = 1; }
  else { const d = s.dur || player.duration; if (d > 0) { progress = Math.min(1, Math.max(0, player.currentTime / (d * 0.9))); } }
  let remaining = Math.floor(progress * totalChars);
  ctx.font = FONT; ctx.fillStyle = '#ffffff'; ctx.textBaseline = 'middle';
  const lh = 50;
  const startY = lines.length <= 1 ? canvas.height / 2 : Math.max(40, (canvas.height - lines.length * lh) / 2 + lh / 2);
  let penX = 60, penY = startY;
  for (let i = 0; i < lines.length; i++) {
    const take = Math.min(lines[i].length, Math.max(0, remaining));
    const vis = lines[i].slice(0, take).join('');
    const y = startY + i * lh;
    ctx.fillText(vis, 60, y);
    if (take > 0) { penX = 60 + ctx.measureText(vis).width + 6; penY = y; }
    remaining -= lines[i].length;
  }
  if (s.audio && !player.paused && progress < 1) {
    ctx.beginPath(); ctx.arc(penX, penY, 8, 0, Math.PI * 2);
    ctx.fillStyle = '#ffc107'; ctx.fill();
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
