import pathlib

CSS = """ .wbox{padding:6px 0 10px 14px}
 .weq{font-size:26px;line-height:52px;color:#1a237e}
 .wgrp{display:inline-block;margin-right:2px;white-space:nowrap}
 .wgrp button{width:30px;height:30px;padding:0;border-radius:50%;font-size:20px;line-height:26px;background:#e8eaf6;color:#1a237e;border:1px solid #9fa8da;margin:0 3px}
 .wgrp b{display:inline-block;min-width:24px;text-align:center;color:#c62828}
 .wsep{padding:0 8px}
 .wtbl table{border-collapse:collapse;font-size:18px;margin-top:6px}
 .wtbl th,.wtbl td{border:1px solid #9aa5b1;padding:2px 16px;text-align:center;background:rgba(255,255,255,.85)}
 .wst{font-size:20px;font-weight:600;margin-top:8px}
</style></head><body>"""

WIDGET = r"""function addWidget(wd) {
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
function measure(s) {"""

p = pathlib.Path("src/engines/lesson_player.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ("</style></head><body>", CSS),
 ("function measure(s) {", WIDGET),
 ("  if (s.graph) { curGraph = addGraphBlock(s, false); } else { curText = addTextBlock(s, false); }",
  "  if (s.widget) { addTextBlock(s, true); addWidget(s.widget); }\n  else if (s.graph) { curGraph = addGraphBlock(s, false); } else { curText = addTextBlock(s, false); }"),
]
for old, new in pairs:
    print("player matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")

p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
pairs = [
 ('["math", "physics", "science", "history", "bangla", "english"],',
  '["math", "physics", "chemistry", "science", "history", "bangla", "english"],'),
 ('"physics": "পদার্থবিজ্ঞান (Physics)",',
  '"physics": "পদার্থবিজ্ঞান (Physics)",\n            "chemistry": "রসায়ন (Chemistry)",'),
 ('"physics": "20 m/s বেগে 30° কোণে ছোড়া বল",',
  '"physics": "20 m/s বেগে 30° কোণে ছোড়া বল",\n        "chemistry": "H2 + O2 -> H2O",'),
 ("from src.engines.physics_lesson import physics_lesson",
  "from src.engines.physics_lesson import physics_lesson\nfrom src.engines.chem_lesson import chem_lesson"),
 ('(physics_lesson(topic, level) if subject == "physics" else None))',
  '(physics_lesson(topic, level) if subject == "physics" else (chem_lesson(topic, level) if subject == "chemistry" else None)))'),
]
for old, new in pairs:
    print("app matches:", s.count(old))
    if s.count(old) == 1:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
