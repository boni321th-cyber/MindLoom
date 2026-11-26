import pathlib

def patch(path, pairs, allow_two=False):
    p = pathlib.Path(path)
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        c = s.count(old)
        print(path, "| matches:", c)
        if c == 1 or (allow_two and c in (1, 2)):
            s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")

patch("src/engines/voice_engine.py", [
    ('self.rate = "-8%"', 'self.rate = "+0%"'),
    ('self.pitch = "+3Hz"', 'self.pitch = "+3Hz"\n        self.volume = "+50%"'),
    ("pitch=self.pitch", "pitch=self.pitch,\n                    volume=self.volume"),
    ("{self.rate}|{self.pitch}|", "{self.rate}|{self.pitch}|{self.volume}|"),
])

# app.py: হেডার বাদ, ক্যাপশন প্লেয়ারে, ব্যাখ্যার অডিও
p = pathlib.Path("app.py")
s = p.read_text(encoding="utf-8")
a, b = "# Header", "# Sidebar"
print("app header markers:", s.count(a), s.count(b))
CSS = '''# (হেডার বাদ) পুরো পর্দার উচ্চতা, স্ক্রল ছাড়া
st.markdown("""<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {display:none !important;}
.block-container, [data-testid="stMainBlockContainer"] {padding-top:.4rem !important; padding-bottom:0 !important; max-width:100% !important;}
[data-testid="stVerticalBlock"] {gap:0 !important;}
iframe {height: calc(100vh - 20px) !important;}
</style>""", unsafe_allow_html=True)

'''
if s.count(a) == 1 and s.count(b) == 1 and s.index(a) < s.index(b):
    s = s[:s.index(a)] + CSS + s[s.index(b):]
p.write_text(s, encoding="utf-8")

patch("app.py", [
    ("    st.caption(f\"পাঠ: {lesson.get('title', '')} • মোট {len(raw)} ধাপ • {lesson.get('_model', '?')}\")",
     "    meta = f\"{lesson.get('title', '')} • {lesson.get('_model', '?')}\""),
    ("LessonPlayer.generate_html(items)", "LessonPlayer.generate_html(items, meta)"),
    ('    return {**item, "audio": audio_b64}',
     '''    more = item.get("more")
    if more:
        mp = managers["voice"].generate_voice(more["say"], lang="bengali")
        mb = ""
        if mp and Path(mp).name != "test_output.mp3" and Path(mp).exists():
            mb = base64.b64encode(Path(mp).read_bytes()).decode("utf-8")
        more = {**more, "audio": mb}
    return {**item, "audio": audio_b64, "more": more}'''),
])

# একঘাত সমীকরণ: "বুঝিনি" ব্যাখ্যা তিনটি ধাপে
HELPERS = '''def _more_const(b1, d1, rhs2):
    t = _spk(abs(b1))
    verb = "বিয়োগ" if b1 > 0 else "যোগ"
    line = (f"{_num(d1)} − {_num(b1)} = {_num(rhs2)}" if b1 > 0 else f"{_num(d1)} + {_num(abs(b1))} = {_num(rhs2)}")
    say = ("আরেকভাবে ভাবি। সমীকরণ একটা দাঁড়িপাল্লার মতো। বাম পাশ থেকে যা সরাই, ডান পাশ থেকেও তা-ই সরাতে হয়, নইলে পাল্লা কাত হয়ে যায়। "
           "এখানে ডান পাশে " + _spk(d1) + " " + verb + " " + t + " করলে হয় " + _spk(rhs2) + "। আর বাম পাশে শুধু এক্স-ওয়ালা অংশটা থাকে।")
    return {"say": say, "lines": ["দাঁড়িপাল্লা: দুই পাশে একই কাজ", line]}


def _more_div(a2, rhs2, value):
    if a2.q == 1 and a2 >= 2:
        say = ("আরেকভাবে ভাবি। এক্স-এর সামনে " + _spk(a2) + " মানে " + _spk(a2) + "টি এক্স আছে, আর তাদের মোট মান " + _spk(rhs2) +
               "। সবগুলো সমান হলে একটার ভাগে পড়ে " + _spk(rhs2) + " ভাগ " + _spk(a2) + ", যা " + _spk(value) + "। তাই একটা এক্স-এর মান " + _spk(value) + "।")
        return {"say": say, "lines": [f"{_num(a2)} টি x = {_num(rhs2)}", f"১টি x = {_num(rhs2)} ÷ {_num(a2)} = {_num(value)}"]}
    say = "আরেকভাবে ভাবি। এক্স একা করতে হলে তার সামনের সংখ্যা দিয়ে দুই পাশকে ভাগ করতে হয়। তাহলে এক্স-এর সামনে এক থাকে, আর তখনই এক্সের মান পাওয়া যায়।"
    return {"say": say, "lines": [f"{_num(rhs2)} ÷ {_p(a2)} = {_num(value)}"]}


def _more_x(c1):
    say = ("আরেকভাবে ভাবি। সব এক্স এক পাশে না আনলে এক্সের মান বের করা যায় না। তাই ডান পাশের " + _spkx(c1) +
           " সরাতে দুই পাশেই একই কাজ করেছি, যাতে সমীকরণ ঠিক থাকে।")
    return {"say": say, "lines": ["লক্ষ্য: সব এক্স এক পাশে"]}


def _degenerate(topic, level, L, R, ls, rs, a1, b1, c1, d1):'''

patch("src/engines/equation_lesson.py", [
    ("def _degenerate(topic, level, L, R, ls, rs, a1, b1, c1, d1):", HELPERS),
    ('def add(say, new_lines, note="", hold=False, answers=None):',
     'def add(say, new_lines, note="", hold=False, answers=None, more=None):'),
    ('"note": note, "graph": None, "hold": hold, "answers": answers})',
     '"note": note, "graph": None, "hold": hold, "answers": answers, "more": more})'),
    ('lines, "দুই পাশে " + sg + tb)', 'lines, "দুই পাশে " + sg + tb, more=_more_const(b1, d1, rhs2))'),
    ('lines, "দুই পাশে " + sg + tx)', 'lines, "দুই পাশে " + sg + tx, more=_more_x(c1))'),
    ('lines, "দুই পাশকে " + _p(a2) + " দিয়ে ভাগ")', 'lines, "দুই পাশকে " + _p(a2) + " দিয়ে ভাগ", more=_more_div(a2, rhs2, value))'),
], allow_two=True)
