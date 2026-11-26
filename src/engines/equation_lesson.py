import re
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application)

_X = sp.Symbol("x", real=True)
_TR = standard_transformations + (implicit_multiplication_application,)
_BN2EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN2BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _side(txt):
    t = txt.strip()
    if not t or len(t) > 60 or "**" in t or re.search(r"[^0-9x+\-*/()\s]", t):
        return None
    if any(len(n) > 6 for n in re.findall(r"\d+", t)):
        return None
    try:
        return parse_expr(t, local_dict={"x": _X}, transformations=_TR)
    except Exception:
        return None


def _parse(topic):
    s = str(topic or "").translate(_BN2EN)
    s = s.replace("−", "-").replace("×", "*").replace("÷", "/").replace("X", "x")
    if s.count("=") != 1:
        return None
    left, right = s.split("=")
    L, R = _side(left), _side(right)
    if L is None or R is None:
        return None
    return L, R, left.strip(), right.strip()


def _num(v):
    v = sp.Rational(v)
    return (str(v.p) if v.q == 1 else f"{v.p}/{v.q}").replace("-", "−")


def _p(v):
    v = sp.Rational(v)
    return "(" + _num(v) + ")" if (v < 0 or v.q != 1) else _num(v)


def _lin(a, b):
    a, b = sp.Rational(a), sp.Rational(b)
    out = ""
    if a != 0:
        if a == 1:
            out = "x"
        elif a == -1:
            out = "−x"
        elif a.q == 1:
            out = _num(a) + "x"
        else:
            out = "(" + _num(a) + ")x"
    if b != 0 or a == 0:
        if out == "":
            out = _num(b)
        else:
            out += (" + " if b > 0 else " − ") + _num(abs(b))
    return out


def _bn_int(n):
    return str(int(n)).translate(_EN2BN)


def _spk(v):
    v = sp.Rational(v)
    neg = v < 0
    v = abs(v)
    s = _bn_int(v.p) if v.q == 1 else _bn_int(v.p) + " বাই " + _bn_int(v.q)
    return ("মাইনাস " if neg else "") + s


def _spkx(c):
    return "এক্স" if abs(c) == 1 else _spk(abs(c)) + " এক্স"


def _more_const(b1, d1, rhs2):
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


def _degenerate(topic, level, L, R, ls, rs, a1, b1, c1, d1):
    """x cancels out: either always true (infinitely many solutions) or never true (no solution)."""
    lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"

    def pick(bg, im, ad):
        return {"beginner": bg, "intermediate": im, "advanced": ad}[lv]

    eq_text = ls.replace("-", "−").replace("*", "×") + " = " + rs.replace("-", "−").replace("*", "×")
    steps, written = [], []

    def add(say, new_lines, note="", hold=False, answers=None, more=None):
        steps.append({"say": say, "text": "\n".join(new_lines), "prev": "\n".join(written[-5:]),
                      "note": note, "graph": None, "hold": hold, "answers": answers, "more": more})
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


def equation_lesson(topic, level="beginner"):
    """Linear equation in x taught step by step. Every number comes from SymPy, not from an AI."""
    parsed = _parse(topic)
    if parsed is None:
        return None
    try:
        L, R, ls, rs = parsed
        pl, pr = sp.Poly(sp.expand(L), _X), sp.Poly(sp.expand(R), _X)
        if pl.degree() > 1 or pr.degree() > 1:
            return None
        a1, b1 = sp.Rational(pl.coeff_monomial(_X)), sp.Rational(pl.coeff_monomial(1))
        c1, d1 = sp.Rational(pr.coeff_monomial(_X)), sp.Rational(pr.coeff_monomial(1))
        a2 = a1 - c1
        if a2 == 0:
            return _degenerate(topic, level, L, R, ls, rs, a1, b1, c1, d1)
        rhs2 = d1 - b1
        value = rhs2 / a2
        valL = sp.nsimplify(L.subs(_X, value))
        valR = sp.nsimplify(R.subs(_X, value))
        if sp.simplify(valL - valR) != 0:
            return None

        lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"

        def pick(b, i, a):
            return {"beginner": b, "intermediate": i, "advanced": a}[lv]

        eq_text = ls.replace("-", "−").replace("*", "×") + " = " + rs.replace("-", "−").replace("*", "×")
        steps, written = [], []

        def add(say, new_lines, note="", hold=False, answers=None, more=None):
            steps.append({"say": say, "text": "\n".join(new_lines), "prev": "\n".join(written[-5:]),
                          "note": note, "graph": None, "hold": hold, "answers": answers, "more": more})
            written.extend(new_lines)

        add(pick("এখন আমরা একটা সমীকরণ সমাধান করব। সমীকরণ হলো একটা দাঁড়িপাল্লার মতো, যার দুই পাশের ওজন সমান। আমাদের কাজ হলো এক্স-এর মান বের করা, যাতে দুই পাশ সমান থাকে।",
                  "এই সমীকরণে এক্স-এর মান বের করতে হবে। নিয়ম একটাই: যা-ই করি, দুই পাশেই সমানভাবে করব।",
                  "এই একঘাত সমীকরণটা সমাধান করব। লক্ষ্য হলো এক্স-কে একা করা, তারপর মান বসিয়ে যাচাই করা।"),
            [eq_text])

        simp = _lin(a1, b1) + " = " + _lin(c1, d1)
        needs = ("(" in ls + rs) or ls.count("x") > 1 or rs.count("x") > 1
        if needs and simp.replace(" ", "") != eq_text.replace(" ", ""):
            add(pick("প্রথমে বন্ধনী খুলে আর একই ধরনের পদগুলো একসঙ্গে করে সমীকরণটাকে সহজ করি।",
                     "আগে বন্ধনী খুলে, একই ধরনের পদ একসঙ্গে করি।",
                     "সরল করি।"),
                [simp], "সরল করা")

        if c1 != 0:
            tx = "x" if abs(c1) == 1 else (_num(abs(c1)) + "x" if abs(c1).q == 1 else "(" + _num(abs(c1)) + ")x")
            sg = "−" if c1 > 0 else "+"
            act = ("দুই পাশ থেকেই " + _spkx(c1) + " বিয়োগ করি") if c1 > 0 else ("দুই পাশেই " + _spkx(c1) + " যোগ করি")
            res = _lin(a2, b1) + " = " + _num(d1)
            lines = [f"{_lin(a1, b1)} {sg} {tx} = {_lin(c1, d1)} {sg} {tx}", res] if lv == "beginner" else [res]
            add(pick("ডান পাশেও এক্স আছে। সব এক্স এক পাশে আনতে " + act + "। দুই পাশে একই কাজ করছি, তাই দাঁড়িপাল্লা সমান থাকে।",
                     "ডান পাশের এক্স সরাতে " + act + "।",
                     act + "।"),
                lines, "দুই পাশে " + sg + tx, more=_more_x(c1))

        if b1 != 0:
            tb = _num(abs(b1))
            sg = "−" if b1 > 0 else "+"
            act = ("দুই পাশ থেকেই " + _spk(abs(b1)) + " বিয়োগ করি") if b1 > 0 else ("দুই পাশেই " + _spk(abs(b1)) + " যোগ করি")
            has = (_spk(abs(b1)) + " যোগ আছে") if b1 > 0 else (_spk(abs(b1)) + " বিয়োগ আছে")
            res = _lin(a2, 0) + " = " + _num(rhs2)
            lines = [f"{_lin(a2, b1)} {sg} {tb} = {_num(d1)} {sg} {tb}", res] if lv == "beginner" else [res]
            add(pick("বাম পাশে এক্স-এর সঙ্গে " + has + "। এটা সরাতে " + act + "। দুই পাশে একই কাজ করি, তাই দুই পাশ সমান থাকে।",
                     "বাম পাশের ধ্রুবক পদটা সরাতে " + act + "।",
                     act + "।"),
                lines, "দুই পাশে " + sg + tb, more=_more_const(b1, d1, rhs2))

        if a2 != 1:
            res = "x = " + _num(value)
            lines = [f"{_lin(a2, 0)} ÷ {_p(a2)} = {_num(rhs2)} ÷ {_p(a2)}", res] if lv == "beginner" else [res]
            add(pick("এখন " + _spk(a2) + " গুণ এক্স সমান " + _spk(rhs2) + "। এক্স একা করতে দুই পাশকে " + _spk(a2) + " দিয়ে ভাগ করি। তাই এক্স সমান " + _spk(value) + "।",
                     "এক্সের সহগ " + _spk(a2) + "। দুই পাশকে " + _spk(a2) + " দিয়ে ভাগ করলে এক্স সমান " + _spk(value) + "।",
                     "দুই পাশকে " + _spk(a2) + " দিয়ে ভাগ করি। এক্স সমান " + _spk(value) + "।"),
                lines, "দুই পাশকে " + _p(a2) + " দিয়ে ভাগ", more=_more_div(a2, rhs2, value))

        add(pick("এবার উত্তর ঠিক কি না যাচাই করি। এক্স-এর জায়গায় " + _spk(value) + " বসালে বাম পাশ হয় " + _spk(valL) + ", আর ডান পাশ হয় " + _spk(valR) + "। দুই পাশ সমান, তাই আমাদের উত্তর ঠিক আছে।",
                 "যাচাই করি। এক্স সমান " + _spk(value) + " বসালে বাম পাশ " + _spk(valL) + ", ডান পাশও " + _spk(valR) + "। মিলে গেছে।",
                 "যাচাই: দুই পাশই " + _spk(valL) + "। উত্তর ঠিক।"),
            [f"x = {_num(value)} বসালে", f"বাম পাশ = {_num(valL)}", f"ডান পাশ = {_num(valR)} (মিলে গেছে)"],
            "যাচাই")

        seed = len(str(topic))
        A, B, x1 = 3 + seed % 3, 4 + seed % 5, 2 + seed % 4
        C = A * x1 + B
        written.clear()
        add("এবার তুমি নিজে চেষ্টা করো। সমীকরণটা হলো " + _bn_int(A) + " এক্স যোগ " + _bn_int(B) + " সমান " + _bn_int(C) + "। খাতায় ধাপে ধাপে সমাধান করো, তারপর পরের ধাপে গিয়ে উত্তর মিলিয়ে নাও।",
            ["তোমার অনুশীলনী:", f"{A}x + {B} = {C}"], "", hold=True, answers=[str(x1)])
        add("এক্স-এর মান হওয়া উচিত " + _bn_int(x1) + "। তোমার উত্তর মিলেছে তো?",
            [f"x = {x1}"], "উত্তর")

        return {"title": "সমীকরণ সমাধান: " + eq_text, "steps": steps, "_model": "SymPy (কোড-ভিত্তিক)", "_level": lv}
    except Exception:
        return None
