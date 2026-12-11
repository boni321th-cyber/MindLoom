import re
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application)
from src.engines.equation_lesson import _num, _p, _spk, _bn_int, _BN2EN

_X = sp.Symbol("x", real=True)
_TR = standard_transformations + (implicit_multiplication_application,)


def _side(txt):
    t = txt.strip()
    if not t or len(t) > 70 or re.search(r"[^0-9x+\-*/()\s]", t):
        return None
    if re.search(r"\*\*(?!2(?!\d))", t):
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
    s = s.replace("²", "**2").replace("^", "**")
    if s.count("=") != 1:
        return None
    left, right = s.split("=")
    L, R = _side(left), _side(right)
    if L is None or R is None:
        return None
    return L, R


def _cx(v, var):
    v = sp.Rational(v)
    if abs(v) == 1:
        return var
    return (_num(abs(v)) if v.q == 1 else "(" + _num(abs(v)) + ")") + var


def _quad(a, b, c):
    a, b, c = sp.Rational(a), sp.Rational(b), sp.Rational(c)
    out = ("−" if a < 0 else "") + _cx(a, "x²")
    if b != 0:
        out += (" + " if b > 0 else " − ") + _cx(b, "x")
    if c != 0:
        out += (" + " if c > 0 else " − ") + _num(abs(c))
    return out + " = 0"


def _f2(v):
    return f"{float(v):.2f}".rstrip("0").rstrip(".").replace("-", "−")


def _dec(v):
    v = float(v)
    ip, fp = f"{abs(v):.2f}".split(".")
    out = _bn_int(int(ip)) + " দশমিক " + " ".join(_bn_int(int(ch)) for ch in fp)
    return ("মাইনাস " if v < 0 else "") + out


def _fac_str(f):
    s = str(f).replace("**2", "²")
    s = re.sub(r"(?<=\d)\*(?=x)", "", s).replace("*", "").replace("-", "−")
    return s


def quadratic_lesson(topic, level="beginner"):
    """Quadratic equation taught step by step. Every number comes from SymPy, not from an AI."""
    parsed = _parse(topic)
    if parsed is None:
        return None
    try:
        L, R = parsed
        for side in (L, R):
            if sp.Poly(sp.expand(side), _X).degree() > 2:
                return None
        P = sp.Poly(sp.expand(L - R), _X)
        if P.degree() != 2:
            return None
        a0 = sp.Rational(P.coeff_monomial(_X ** 2))
        b0 = sp.Rational(P.coeff_monomial(_X))
        c0 = sp.Rational(P.coeff_monomial(1))

        k = sp.Integer(sp.ilcm(a0.q, b0.q, c0.q))
        if a0 * k < 0:
            k = -k
        a, b, c = a0 * k, b0 * k, c0 * k
        D = b * b - 4 * a * c

        roots, perfect, s = [], False, None
        if D >= 0:
            sq, exact = sp.integer_nthroot(int(D), 2)
            perfect, s = bool(exact), sp.Integer(sq)
            if D > 0:
                if perfect:
                    roots = [(-b + s) / (2 * a), (-b - s) / (2 * a)]
                else:
                    roots = [(-b + sp.sqrt(D)) / (2 * a), (-b - sp.sqrt(D)) / (2 * a)]
            else:
                roots = [-b / (2 * a)]
        for r in roots:
            if abs(complex(sp.N(L.subs(_X, r) - R.subs(_X, r)))) > 1e-9:
                return None

        lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"

        def pick(bg, im, ad):
            return {"beginner": bg, "intermediate": im, "advanced": ad}[lv]

        eq_text = (str(topic).strip().replace("**2", "²").replace("^2", "²")
                   .replace("-", "−").replace("*", "×"))
        steps, written = [], []

        def add(say, new_lines, note="", hold=False, answers=None):
            steps.append({"say": say, "text": "\n".join(new_lines), "prev": "\n".join(written[-5:]),
                          "note": note, "graph": None, "hold": hold, "answers": answers})
            written.extend(new_lines)

        add(pick("এবার আমরা একটা দ্বিঘাত সমীকরণ সমাধান করব। যে সমীকরণে এক্স-এর সর্বোচ্চ ঘাত দুই, তাকে দ্বিঘাত সমীকরণ বলে। এর সাধারণত দুটি সমাধান পাওয়া যায়।",
                  "এই দ্বিঘাত সমীকরণটা নিশ্চায়ক আর সূত্র দিয়ে সমাধান করব।",
                  "এই দ্বিঘাত সমীকরণটা নিশ্চায়ক দিয়ে সমাধান করে মান বসিয়ে যাচাই করব।"),
            [eq_text])

        std0 = _quad(a0, b0, c0)
        if std0.replace(" ", "") != eq_text.replace(" ", ""):
            add(pick("সমীকরণটাকে প্রথমে সাধারণ আকারে সাজাই। অর্থাৎ সব পদ এক পাশে এনে অন্য পাশে শূন্য রাখি।",
                     "আগে সব পদ এক পাশে এনে সাধারণ আকারে সাজাই।",
                     "সাধারণ আকারে লিখি।"),
                [std0], "সাধারণ আকার")

        if k != 1:
            add("সহগগুলো সহজ করতে দুই পাশকে " + _spk(k) + " দিয়ে গুণ করি।",
                [_quad(a, b, c)], "দুই পাশকে " + _p(k) + " দিয়ে গুণ")

        add(pick("এখন সহগগুলো চিনে নিই। এক্স স্কয়ারের সহগ হলো এ, এক্সের সহগ হলো বি, আর ধ্রুবক পদ হলো সি। এখানে এ সমান " + _spk(a) + ", বি সমান " + _spk(b) + ", আর সি সমান " + _spk(c) + "।",
                 "এখানে এ সমান " + _spk(a) + ", বি সমান " + _spk(b) + ", সি সমান " + _spk(c) + "।",
                 "এ সমান " + _spk(a) + ", বি সমান " + _spk(b) + ", সি সমান " + _spk(c) + "।"),
            [f"a = {_num(a)},  b = {_num(b)},  c = {_num(c)}"])

        d_lines = ["D = b² − 4ac", f"D = {_p(b)}² − 4·{_p(a)}·{_p(c)}", f"D = {_num(b * b)} − {_p(4 * a * c)} = {_num(D)}"]
        add(pick("এবার নিশ্চায়ক বের করি। নিশ্চায়ক বলে দেয় সমীকরণের কয়টা বাস্তব সমাধান আছে। নিশ্চায়ক সমান বি-র বর্গ বিয়োগ চার এ সি। এখানে বি-র বর্গ " + _spk(b * b) + ", আর চার এ সি হলো " + _spk(4 * a * c) + "। তাই নিশ্চায়ক " + _spk(D) + "।",
                 "নিশ্চায়ক সমান বি-র বর্গ বিয়োগ চার এ সি, যার মান " + _spk(D) + "।",
                 "নিশ্চায়ক " + _spk(D) + "।"),
            d_lines if lv == "beginner" else [d_lines[0], d_lines[2]], "নিশ্চায়ক")

        if D < 0:
            add("নিশ্চায়ক ঋণাত্মক। তাই বাস্তব সংখ্যায় এই সমীকরণের কোনো সমাধান নেই।",
                ["D < 0", "বাস্তব সমাধান নেই"], "বাস্তব সমাধান নেই")
            real_part = sp.simplify(-b / (2 * a))
            imaginary_part = sp.simplify(sp.sqrt(-D) / (2 * abs(a)))
            real_text = sp.sstr(real_part).replace("sqrt", "√")
            imag_text = sp.sstr(imaginary_part).replace("sqrt", "√")
            if real_part == 0:
                roots_text = f"x = ± {imag_text}i"
            else:
                roots_text = f"x = {real_text} + {imag_text}i অথবা x = {real_text} − {imag_text}i"
            formula = "x = (−b ± i√(−D)) / 2a"
            add("বাস্তব সমাধান না থাকলেও জটিল সংখ্যায় দুটি অনুবন্ধী মূল পাওয়া যায়। সূত্রে মান বসালে মূল দুটি নিচের মতো হয়।",
                [formula, roots_text], "জটিল সংখ্যায় সমাধান")
        elif D == 0:
            add(pick("নিশ্চায়ক শূন্য, তাই দুটি সমাধান সমান, অর্থাৎ একটাই মান পাব। সূত্র হলো এক্স সমান মাইনাস বি ভাগ দুই এ। মান বসালে এক্স সমান " + _spk(roots[0]) + "।",
                     "নিশ্চায়ক শূন্য, তাই একটাই মূল। এক্স সমান " + _spk(roots[0]) + "।",
                     "নিশ্চায়ক শূন্য, দ্বিপদী মূল। এক্স সমান " + _spk(roots[0]) + "।"),
                ["x = −b / 2a", f"x = {_num(-b)} / {_num(2 * a)} = {_num(roots[0])}"] if lv == "beginner"
                else [f"x = {_num(-b)} / {_num(2 * a)} = {_num(roots[0])}"],
                "একটাই মূল")
        else:
            sub = f"x = ({_num(-b)} ± √{_num(D)}) / {_num(2 * a)}"
            if perfect:
                sub2 = f"x = ({_num(-b)} ± {_num(s)}) / {_num(2 * a)}"
                lines = (["x = (−b ± √D) / 2a", sub, sub2] if lv == "beginner" else [sub, sub2])
            else:
                lines = (["x = (−b ± √D) / 2a", sub] if lv == "beginner" else [sub])
            add(pick("নিশ্চায়ক ধনাত্মক, তাই দুটি ভিন্ন বাস্তব সমাধান আছে। এবার সূত্র ব্যবহার করি। এক্স সমান মাইনাস বি, প্লাস অথবা মাইনাস ডি-র বর্গমূল, পুরোটাকে দুই এ দিয়ে ভাগ। মান বসাই।",
                     "নিশ্চায়ক ধনাত্মক, তাই দুটি ভিন্ন সমাধান। সূত্রে মান বসাই।",
                     "নিশ্চায়ক ধনাত্মক। সূত্রে মান বসাই।"),
                lines, "সূত্রে মান বসানো")
            if perfect:
                add("তাই এক্স সমান " + _spk(-b + s) + " ভাগ " + _spk(2 * a) + ", অর্থাৎ " + _spk(roots[0]) + "। অথবা এক্স সমান " + _spk(-b - s) + " ভাগ " + _spk(2 * a) + ", অর্থাৎ " + _spk(roots[1]) + "।",
                    [f"x = {_num(-b + s)} / {_num(2 * a)} = {_num(roots[0])}",
                     f"x = {_num(-b - s)} / {_num(2 * a)} = {_num(roots[1])}"], "দুটি সমাধান")
            else:
                add("বর্গমূল পূর্ণসংখ্যা নয়, তাই মূল দুটো দশমিকে প্রায় " + _dec(roots[0]) + " আর " + _dec(roots[1]) + "।",
                    [f"x = ({_num(-b)} + √{_num(D)}) / {_num(2 * a)} ≈ {_f2(roots[0])}",
                     f"x = ({_num(-b)} − √{_num(D)}) / {_num(2 * a)} ≈ {_f2(roots[1])}"], "দুটি সমাধান (প্রায়)")

        if D >= 0 and perfect:
            fac = sp.factor(sp.expand(a * _X ** 2 + b * _X + c))
            if not fac.is_Add:
                add(pick("এবার আরেকভাবে মিলিয়ে দেখি। রাশিটাকে উৎপাদকে ভাঙলে বোর্ডের গুণফলটা পাই। দুটি রাশির গুণফল শূন্য হলে অন্তত একটি শূন্য হতেই হয়। তাই প্রতিটি উৎপাদককে শূন্য ধরলে একই মান পাওয়া যায়।",
                         "উৎপাদকে ভেঙে মিলিয়ে দেখি। প্রতিটি উৎপাদককে শূন্য ধরলে একই মান আসে।",
                         "উৎপাদকে ভাঙলে একই মূল পাই।"),
                    [_fac_str(fac) + " = 0"], "উৎপাদকে ভেঙে যাচাই")
            for r in roots:
                vL, vR = sp.nsimplify(L.subs(_X, r)), sp.nsimplify(R.subs(_X, r))
                add(pick("এবার এক্স সমান " + _spk(r) + " বসিয়ে যাচাই করি। বাম পাশ হয় " + _spk(vL) + ", ডান পাশ হয় " + _spk(vR) + "। দুই পাশ সমান, তাই এই মান ঠিক।",
                         "এক্স সমান " + _spk(r) + " বসালে বাম পাশ " + _spk(vL) + ", ডান পাশ " + _spk(vR) + "। মিলে গেছে।",
                         "এক্স সমান " + _spk(r) + ": দুই পাশই " + _spk(vL) + "। ঠিক।"),
                    [f"x = {_num(r)} বসালে", f"বাম পাশ = {_num(vL)}", f"ডান পাশ = {_num(vR)} (মিলে গেছে)"], "যাচাই")
        elif D > 0:
            lines = []
            for r in roots:
                lines.append(f"x ≈ {_f2(r)} হলে বাম ≈ {_f2(sp.N(L.subs(_X, r)))}, ডান ≈ {_f2(sp.N(R.subs(_X, r)))}")
            add("দুটি মূল বসিয়ে দেখলে দশমিকে দুই পাশ সমান আসে, তাই সমাধান ঠিক আছে।", lines, "যাচাই (প্রায়)")

        seed = len(str(topic))
        r1, r2 = 1 + seed % 4, -(1 + seed % 3)
        written.clear()
        add("এবার তুমি নিজে চেষ্টা করো। বোর্ডের সমীকরণটা খাতায় সমাধান করো, তারপর পরের ধাপে গিয়ে উত্তর মিলিয়ে নাও।",
            ["তোমার অনুশীলনী:", _quad(1, -(r1 + r2), r1 * r2)], "", hold=True, answers=[str(r1), str(r2)])
        add("এক্স সমান " + _spk(r1) + " অথবা এক্স সমান " + _spk(r2) + " হওয়া উচিত। তোমার উত্তর মিলেছে তো?",
            [f"x = {r1}  অথবা  x = {_num(r2)}"], "উত্তর")

        return {"title": "দ্বিঘাত সমীকরণ: " + eq_text, "steps": steps,
                "_model": "SymPy (কোড-ভিত্তিক)", "_level": lv}
    except Exception:
        return None
