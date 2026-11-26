import pathlib

def patch(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old)
        print(path, "| matches:", c)
        if c == 1:
            s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")

DEGENERATE = r"""def _degenerate(topic, level, L, R, ls, rs, a1, b1, c1, d1):
    """ + '"""' + r"""x cancels out: either always true (infinitely many solutions) or never true (no solution)."""  + '"""' + r"""
    lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"

    def pick(bg, im, ad):
        return {"beginner": bg, "intermediate": im, "advanced": ad}[lv]

    eq_text = ls.replace("-", "−").replace("*", "×") + " = " + rs.replace("-", "−").replace("*", "×")
    steps, written = [], []

    def add(say, new_lines, note="", hold=False, answers=None):
        steps.append({"say": say, "text": "\n".join(new_lines), "prev": "\n".join(written[-5:]),
                      "note": note, "graph": None, "hold": hold, "answers": answers})
        written.extend(new_lines)

    add(pick("এই সমীকরণটা একটু অন্যরকম। দেখি এক্স-এর মান আদৌ বের হয় কি না।",
             "এই সমীকরণে এক্স-এর মান আদৌ বের হয় কি না দেখি।",
             "এই সমীকরণ থেকে এক্সের মান পাওয়া যায় কি না যাচাই করি।"), [eq_text])

    simp = _lin(a1, b1) + " = " + _lin(c1, d1)
    needs = ("(" in ls + rs) or ls.count("x") > 1 or rs.count("x") > 1
    if needs and simp.replace(" ", "") != eq_text.replace(" ", ""):
        add("প্রথমে বন্ধনী খুলে আর একই ধরনের পদ একসঙ্গে করে সমীকরণটাকে সহজ করি।", [simp], "সরল করা")

    if c1 != 0:
        tx = "x" if abs(c1) == 1 else (_num(abs(c1)) + "x" if abs(c1).q == 1 else "(" + _num(abs(c1)) + ")x")
        sg = "−" if c1 > 0 else "+"
        act = ("দুই পাশ থেকেই " + _spkx(c1) + " বিয়োগ করি") if c1 > 0 else ("দুই পাশেই " + _spkx(c1) + " যোগ করি")
        add(pick("ডান পাশের এক্স সরাতে " + act + "। দেখো, দুই পাশের এক্স একসঙ্গে মুছে গেল। এখন শুধু সংখ্যা বাকি আছে।",
                 "এক্স সরাতে " + act + "। এক্স মুছে গেল, শুধু সংখ্যা বাকি।",
                 act + "। এক্স কেটে যায়।"),
            [f"{_lin(a1, b1)} {sg} {tx} = {_lin(c1, d1)} {sg} {tx}", _num(b1) + " = " + _num(d1)],
            "দুই পাশে " + sg + tx)

    if b1 == d1:
        vL, vR = sp.nsimplify(L.subs(_X, 2)), sp.nsimplify(R.subs(_X, 2))
        add(pick("দুই পাশে এখন " + _spk(b1) + " সমান " + _spk(d1) + "। এটা সবসময়ই সত্য। তাই এক্স-এর যেকোনো মান বসালেই সমীকরণটা মিলে যাবে। অর্থাৎ এই সমীকরণের অসংখ্য সমাধান আছে।",
                 "দুই পাশই সমান, এটা সবসময় সত্য। তাই সমীকরণের অসংখ্য সমাধান।",
                 "এটা একটা অভেদ। যেকোনো এক্স সমাধান, অসংখ্য সমাধান।"),
            ["সবসময় সত্য", "অসংখ্য সমাধান"], "অসংখ্য সমাধান")
        add("একটা মান বসিয়ে দেখি। এক্স সমান দুই বসালে বাম পাশ " + _spk(vL) + ", ডান পাশও " + _spk(vR) + "। মিলে গেছে। অন্য যেকোনো মান বসালেও মিলবে।",
            ["x = 2 বসালে", f"বাম পাশ = {_num(vL)}", f"ডান পাশ = {_num(vR)} (মিলে গেছে)"], "যাচাই")
    else:
        vL, vR = sp.nsimplify(L.subs(_X, 0)), sp.nsimplify(R.subs(_X, 0))
        add(pick("দুই পাশে এখন " + _spk(b1) + " সমান " + _spk(d1) + "। কিন্তু এটা কখনোই সত্য নয়। তাই এক্স-এর কোনো মানের জন্যই সমীকরণটা মিলবে না। অর্থাৎ এই সমীকরণের কোনো সমাধান নেই।",
                 "দুই পাশ কখনো সমান হয় না। তাই সমীকরণের কোনো সমাধান নেই।",
                 "অসঙ্গতি। কোনো সমাধান নেই।"),
            ["কখনো সত্য নয়", "কোনো সমাধান নেই"], "সমাধান নেই")
        add("একটা মান বসিয়ে দেখি। এক্স সমান শূন্য বসালে বাম পাশ " + _spk(vL) + ", আর ডান পাশ " + _spk(vR) + "। দুটো সমান নয়। অন্য মান বসালেও একই কথা।",
            ["x = 0 বসালে", f"বাম পাশ = {_num(vL)}", f"ডান পাশ = {_num(vR)} (মিলছে না)"], "যাচাই")
    return {"title": "সমীকরণ: " + eq_text, "steps": steps, "_model": "SymPy (কোড-ভিত্তিক)", "_level": lv}


def equation_lesson(topic, level="beginner"):"""

patch("src/engines/equation_lesson.py", [
    ('def equation_lesson(topic, level="beginner"):', DEGENERATE),
    ("        if a2 == 0:\n            return None",
     "        if a2 == 0:\n            return _degenerate(topic, level, L, R, ls, rs, a1, b1, c1, d1)"),
    ('def add(say, new_lines, note="", hold=False):',
     'def add(say, new_lines, note="", hold=False, answers=None):'),
    ('"note": note, "graph": None, "hold": hold})',
     '"note": note, "graph": None, "hold": hold, "answers": answers})'),
    ('["তোমার অনুশীলনী:", f"{A}x + {B} = {C}"], "", hold=True)',
     '["তোমার অনুশীলনী:", f"{A}x + {B} = {C}"], "", hold=True, answers=[str(x1)])'),
])

patch("src/engines/quadratic_lesson.py", [
    ('def add(say, new_lines, note="", hold=False):',
     'def add(say, new_lines, note="", hold=False, answers=None):'),
    ('"note": note, "graph": None, "hold": hold})',
     '"note": note, "graph": None, "hold": hold, "answers": answers})'),
    ('["তোমার অনুশীলনী:", _quad(1, -(r1 + r2), r1 * r2)], "", hold=True)',
     '["তোমার অনুশীলনী:", _quad(1, -(r1 + r2), r1 * r2)], "", hold=True, answers=[str(r1), str(r2)])'),
])

ANSJS = r"""const ansRow = document.getElementById('answerRow');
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
function measure(s) {"""

patch("src/engines/lesson_player.py", [
    ("#info{opacity:.8;font-size:.95rem}",
     "#info{opacity:.8;font-size:.95rem}\n .ansrow{display:none;gap:8px}\n .ansrow input{flex:1;padding:10px 12px;border-radius:8px;border:2px solid #00d4aa;background:#1a1a1a;color:#fff;font-size:1rem}\n #fb{min-height:1.2em;font-weight:bold}"),
    ('<div id="info"></div>',
     '<div id="answerRow" class="ansrow"><input id="ans" type="text" placeholder="তোমার উত্তর (একাধিক হলে কমা দিয়ে লেখো)"><button id="check">যাচাই করো</button></div>\n <div id="fb"></div>\n <div id="info"></div>'),
    ("lines = wrap(s.text); prevLines = s.prev ? wrap(s.prev) : [];",
     "lines = wrap(s.text); prevLines = s.prev ? wrap(s.prev) : [];\n  ansRow.style.display = s.answers ? 'flex' : 'none'; fb.textContent = ''; ans.value = '';"),
    ("function measure(s) {", ANSJS),
])

patch("app.py", [
    ("from src.engines.quadratic_lesson import quadratic_lesson",
     "from src.engines.quadratic_lesson import quadratic_lesson\nfrom src.engines.graph_topic import graph_topic_lesson"),
    ("(equation_lesson(topic, level) or quadratic_lesson(topic, level))",
     "(equation_lesson(topic, level) or quadratic_lesson(topic, level) or graph_topic_lesson(topic, level))"),
    ("managers['ai'].generate_lesson(\"math\", \"y = x² - 3x + 2\", \"Bengali\")",
     "(graph_topic_lesson(\"y = x² - 3x + 2\") or managers['ai'].generate_lesson(\"math\", \"y = x² - 3x + 2\", \"Bengali\"))"),
])
