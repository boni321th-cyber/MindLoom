import math
import re
import pint
import sympy as sp

_UR = pint.UnitRegistry()
_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
_UNSUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_BNDIG = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

# বইয়ের মতো গোল সংখ্যা। আপনার বইয়ে অন্য মান থাকলে এখানে বদলান।
_MASS = {"H": 1, "He": 4, "Li": 7, "Be": 9, "B": 11, "C": 12, "N": 14, "O": 16, "F": 19, "Ne": 20,
         "Na": 23, "Mg": 24, "Al": 27, "Si": 28, "P": 31, "S": 32, "Cl": 35.5, "Ar": 40, "K": 39,
         "Ca": 40, "Mn": 55, "Fe": 56, "Cu": 63.5, "Zn": 65, "Br": 80, "Ag": 108, "I": 127,
         "Ba": 137, "Hg": 201, "Pb": 207, "Sn": 119}
_EL = {"H": "হাইড্রোজেন", "He": "হিলিয়াম", "Li": "লিথিয়াম", "Be": "বেরিলিয়াম", "B": "বোরন", "C": "কার্বন",
       "N": "নাইট্রোজেন", "O": "অক্সিজেন", "F": "ফ্লুরিন", "Ne": "নিয়ন", "Na": "সোডিয়াম",
       "Mg": "ম্যাগনেসিয়াম", "Al": "অ্যালুমিনিয়াম", "Si": "সিলিকন", "P": "ফসফরাস", "S": "সালফার",
       "Cl": "ক্লোরিন", "Ar": "আর্গন", "K": "পটাশিয়াম", "Ca": "ক্যালসিয়াম", "Mn": "ম্যাঙ্গানিজ",
       "Fe": "আয়রন", "Cu": "কপার", "Zn": "জিংক", "Br": "ব্রোমিন", "Ag": "সিলভার", "I": "আয়োডিন",
       "Ba": "বেরিয়াম", "Hg": "পারদ", "Pb": "সিসা", "Sn": "টিন"}
_LET = {"A": "এ", "B": "বি", "C": "সি", "D": "ডি", "E": "ই", "F": "এফ", "G": "জি", "H": "এইচ", "I": "আই", "J": "জে",
        "K": "কে", "L": "এল", "M": "এম", "N": "এন", "O": "ও", "P": "পি", "Q": "কিউ", "R": "আর", "S": "এস",
        "T": "টি", "U": "ইউ", "V": "ভি", "W": "ডাবলিউ", "X": "এক্স", "Y": "ওয়াই", "Z": "জেড"}
_DIGW = {"0": "জিরো", "1": "ওয়ান", "2": "টু", "3": "থ্রি", "4": "ফোর", "5": "ফাইভ", "6": "সিক্স",
         "7": "সেভেন", "8": "এইট", "9": "নাইন"}
_BANK = ["N2 + H2 -> NH3", "Mg + O2 -> MgO", "Na + Cl2 -> NaCl", "CH4 + O2 -> CO2 + H2O", "Fe + O2 -> Fe2O3",
         "Al + O2 -> Al2O3", "KClO3 -> KCl + O2", "H2O2 -> H2O + O2"]


def _disp(f):
    return re.sub(r"(?<=[A-Za-z)])(\d+)", lambda m: m.group(1).translate(_SUB), f)


def _spell(f):
    out = []
    for t in re.findall(r"[A-Z][a-z]?|\d+|\(|\)", f):
        if t == "(":
            out.append("বন্ধনী")
        elif t == ")":
            out.append("বন্ধনী শেষ")
        elif t.isdigit():
            out.append(" ".join(_DIGW[d] for d in t))
        else:
            out.append(" ".join(_LET[ch.upper()] for ch in t))
    return " ".join(out)


def _bn(n):
    return str(int(n)).translate(_BNDIG)


def _g(v):
    return f"{v:g}"


def _say_num(v):
    s = _g(v)
    if "." in s:
        ip, fp = s.split(".")
        return _bn(ip) + " দশমিক " + " ".join(_bn(ch) for ch in fp)
    return _bn(s)


def _parse_formula(f):
    if not isinstance(f, str) or not f or len(f) > 256:
        return None
    tokens = re.findall(r"[A-Z][a-z]?|\d+|\(|\)", f)
    if any(t.isdigit() and len(t) > 3 for t in tokens):
        return None
    if "".join(tokens) != f:
        return None
    stack, i = [{}], 0
    while i < len(tokens):
        t = tokens[i]
        if t == "(":
            stack.append({})
        elif t == ")":
            if len(stack) == 1:
                return None
            grp, mult = stack.pop(), 1
            if i + 1 < len(tokens) and tokens[i + 1].isdigit():
                mult = int(tokens[i + 1])
                i += 1
            for e, c in grp.items():
                stack[-1][e] = stack[-1].get(e, 0) + c * mult
        elif t.isdigit():
            return None
        else:
            n = 1
            if i + 1 < len(tokens) and tokens[i + 1].isdigit():
                n = int(tokens[i + 1])
                i += 1
            stack[-1][t] = stack[-1].get(t, 0) + n
        i += 1
    return stack[0] if len(stack) == 1 else None


def _parse_eq(text):
    if len(str(text or "")) > 1024:
        return None
    s = str(text or "").translate(_UNSUB)
    for a in ("⟶", "→", "=>", "⇒"):
        s = s.replace(a, "->")
    if "->" not in s and s.count("=") == 1:
        s = s.replace("=", "->")
    if s.count("->") != 1:
        return None
    left, right = s.split("->")

    def side(t):
        out = []
        for part in t.split("+"):
            p = re.sub(r"^\d+", "", re.sub(r"\s+", "", part))
            if not p:
                return None
            out.append(p)
        return out

    L, R = side(left), side(right)
    return (L, R) if L and R else None


def _balance(atoms, nL, elems):
    M = sp.Matrix([[(1 if i < nL else -1) * a.get(e, 0) for i, a in enumerate(atoms)] for e in elems])
    ns = M.nullspace()
    if len(ns) != 1:
        return None
    v = [sp.Rational(x) for x in ns[0]]
    den = 1
    for x in v:
        den = sp.ilcm(den, x.q)
    v = [int(x * den) for x in v]
    if all(x <= 0 for x in v):
        v = [-x for x in v]
    if any(x <= 0 for x in v):
        return None
    g = 0
    for x in v:
        g = math.gcd(g, x)
    v = [x // g for x in v]
    for e in elems:
        if sum(v[i] * atoms[i].get(e, 0) for i in range(nL)) != sum(v[i] * atoms[i].get(e, 0) for i in range(nL, len(atoms))):
            return None
    return v


def _solve(text):
    p = _parse_eq(text)
    if p is None:
        return None
    left, right = p
    species = left + right
    if not (2 <= len(species) <= 6):
        return None
    atoms = [_parse_formula(f) for f in species]
    if any(a is None or not a for a in atoms) or any(e not in _MASS for a in atoms for e in a):
        return None
    nL = len(left)
    elems = []
    for a in atoms:
        for e in a:
            if e not in elems:
                elems.append(e)
    if len(elems) > 6 or {e for a in atoms[:nL] for e in a} != {e for a in atoms[nL:] for e in a}:
        return None
    co = _balance(atoms, nL, elems)
    if co is None or max(co) > 40:
        return None
    return {"species": species, "nL": nL, "atoms": atoms, "elems": elems, "co": co}


def _counts(d, co):
    Lc = {e: 0 for e in d["elems"]}
    Rc = dict(Lc)
    for i, a in enumerate(d["atoms"]):
        tgt = Lc if i < d["nL"] else Rc
        for e, c in a.items():
            tgt[e] += c * co[i]
    return Lc, Rc


def _eq_str(d, c):
    def term(i):
        return ("" if c[i] == 1 else str(c[i])) + _disp(d["species"][i])
    n = len(d["species"])
    return " + ".join(term(i) for i in range(d["nL"])) + " → " + " + ".join(term(i) for i in range(d["nL"], n))


def _count_lines(d, c):
    Lc, Rc = _counts(d, c)
    return [f"{e}:  বাম {Lc[e]}  |  ডান {Rc[e]}  " + ("✓" if Lc[e] == Rc[e] else "✗") for e in d["elems"]]


def _spoken_eq(d, c):
    def term(i):
        return (_bn(c[i]) + " " if c[i] != 1 else "") + _spell(d["species"][i])
    n = len(d["species"])
    return (" যোগ ".join(term(i) for i in range(d["nL"])) + " বিক্রিয়ায় " +
            " যোগ ".join(term(i) for i in range(d["nL"], n)) + " উৎপন্ন হয়")


def chem_lesson(topic, level="beginner"):
    """Balancing a chemical equation. Coefficients from SymPy, masses checked with Pint, no AI numbers."""
    try:
        d = _solve(topic)
    except (ValueError, TypeError, OverflowError, RecursionError):
        return None
    if d is None:
        return None
    try:
        lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"

        def pick(b, i, a):
            return {"beginner": b, "intermediate": i, "advanced": a}[lv]

        sp_, nL, atoms, elems, co = d["species"], d["nL"], d["atoms"], d["elems"], d["co"]
        n = len(sp_)
        ones = [1] * n
        steps = []

        def add(say, lines, note="", hold=False, widget=None):
            steps.append({"say": say, "text": "\n".join(lines), "prev": "", "note": note, "graph": None,
                          "hold": hold, "answers": None, "widget": widget})

        add(pick("রাসায়নিক বিক্রিয়ায় কোনো পরমাণু সৃষ্টি হয় না, ধ্বংসও হয় না। তাই বিক্রিয়ার আগে আর পরে প্রতিটি মৌলের পরমাণুর সংখ্যা সমান থাকতে হয়। একে বলে ভরের সংরক্ষণ সূত্র। যে সমীকরণে এটা মেলে, তাকে সুষম বা সমতাকৃত সমীকরণ বলে। এই সমীকরণটা আমরা সুষম করব।",
                 "বিক্রিয়ায় পরমাণু সৃষ্টি বা ধ্বংস হয় না। তাই দুই পাশে প্রতিটি মৌলের পরমাণু সমান হতে হবে। এই সমীকরণটা সুষম করি।",
                 "ভরের সংরক্ষণ মেনে এই সমীকরণটা সুষম করব।"),
            [_eq_str(d, ones)], "অসুষম সমীকরণ")

        Lc, Rc = _counts(d, ones)
        bad0 = [e for e in elems if Lc[e] != Rc[e]]
        sentences = [_EL.get(e, e) + ": বাম পাশে " + _bn(Lc[e]) + "টি, ডান পাশে " + _bn(Rc[e]) + "টি" for e in elems]
        tail = ("দেখো, " + " আর ".join(_EL.get(e, e) for e in bad0) + "-এর পরমাণুর সংখ্যা মিলছে না।") if bad0 \
            else "সব মৌলের পরমাণু সমান, সমীকরণটা আগে থেকেই সুষম।"
        add(pick("প্রথমে প্রতিটি মৌলের পরমাণু গুনি। " + "। ".join(sentences) + "। " + tail,
                 "পরমাণু গুনি। " + "। ".join(sentences) + "। " + tail,
                 "পরমাণুর হিসাব। " + tail),
            _count_lines(d, ones), "পরমাণু গোনা")

        if co != ones:
            order = sorted(range(n), key=lambda i: (-sum(atoms[i].values()), i))
            cur, first = list(ones), True
            for i in order:
                if co[i] == cur[i]:
                    continue
                cur[i] = co[i]
                Lc, Rc = _counts(d, cur)
                parts = [_EL.get(e, e) + " বাম পাশে " + _bn(Lc[e]) + "টি, ডান পাশে " + _bn(Rc[e]) + "টি" for e in atoms[i]]
                bad = [e for e in elems if Lc[e] != Rc[e]]
                tail = ("এখনো মেলেনি: " + " আর ".join(_EL.get(e, e) for e in bad) + "।") if bad \
                    else "এখন সব মৌলের পরমাণু মিলে গেছে।"
                head = "এবার " + _spell(sp_[i]) + "-এর সামনে " + _bn(co[i]) + " বসাই। "
                note = ("মনে রাখো, সংখ্যা বসাতে হয় সূত্রের সামনে। সূত্রের ভেতরের ছোট সংখ্যা কখনো বদলানো যায় না, কারণ তাহলে পদার্থটাই অন্য হয়ে যায়। "
                        if first else "")
                add(pick(note + head + "তাহলে " + "; ".join(parts) + "। " + tail,
                         head + "তাহলে " + "; ".join(parts) + "। " + tail,
                         head + tail),
                    [_eq_str(d, cur)] + _count_lines(d, cur), "সহগ বসানো")
                first = False

        add("সব মৌলের পরমাণু এখন দুই পাশে সমান। তাই সুষম সমীকরণটা হলো: " + _spoken_eq(d, co) + "।",
            [_eq_str(d, co)] + _count_lines(d, co), "সুষম সমীকরণ")

        lines, Lm, Rm = [], 0.0, 0.0
        for i in range(n):
            m = sum(_MASS[e] * c for e, c in atoms[i].items())
            tot = (co[i] * _UR("mol") * m * _UR("g/mol")).to("g").magnitude
            lines.append(f"{co[i]} mol {_disp(sp_[i])} = {co[i]} × {_g(m)} = {_g(tot)} g")
            if i < nL:
                Lm += tot
            else:
                Rm += tot
        if abs(Lm - Rm) < 1e-9:
            lines += [f"বাম পাশের মোট = {_g(Lm)} g", f"ডান পাশের মোট = {_g(Rm)} g", "দুটো সমান ✓ (ভরের সংরক্ষণ)",
                      "(" + ", ".join(f"{e} = {_g(_MASS[e])}" for e in elems) + ")"]
            add(pick("এবার ভরের সংরক্ষণ সূত্র মিলিয়ে দেখি। প্রতিটি পদার্থের মোলিক ভর হিসাব করলে বাম পাশের মোট ভর " + _say_num(Lm) + " গ্রাম, আর ডান পাশের মোট ভর " + _say_num(Rm) + " গ্রাম। দুটো সমান। কোনো ভর হারায়নি, কোনো ভর বাড়েনি।",
                     "মোলিক ভর ধরে মোট ভর মিলাই। বাম পাশে " + _say_num(Lm) + " গ্রাম, ডান পাশে " + _say_num(Rm) + " গ্রাম। সমান।",
                     "ভর যাচাই: দুই পাশেই " + _say_num(Lm) + " গ্রাম।"),
                lines, "ভর যাচাই")

        dd = None
        start = len(str(topic)) % len(_BANK)
        for k in range(len(_BANK)):
            cand = _solve(_BANK[(start + k) % len(_BANK)])
            if cand and cand["species"] != d["species"]:
                dd = cand
                break
        if dd is not None:
            wspec = {"species": [{"f": _disp(f), "side": "L" if i < dd["nL"] else "R", "atoms": dd["atoms"][i]}
                                 for i, f in enumerate(dd["species"])],
                     "elements": dd["elems"], "start": [1] * len(dd["species"])}
            add("এবার তুমি নিজে চেষ্টা করো। প্লাস আর মাইনাস বোতাম দিয়ে সহগ বদলাও, আর নিচের টেবিলে দেখো কোন মৌলের পরমাণু মিলছে না। সব মিলে গেলে সমীকরণ সুষম হলো।",
                ["তোমার অনুশীলনী:", _eq_str(dd, [1] * len(dd["species"]))], "", hold=True, widget=wspec)
            add("সুষম সমীকরণটা হলো: " + _spoken_eq(dd, dd["co"]) + "। তোমারটা মিলেছে তো?",
                [_eq_str(dd, dd["co"])] + _count_lines(dd, dd["co"]), "উত্তর")

        return {"title": "রাসায়নিক সমীকরণ সমতা: " + _eq_str(d, ones), "steps": steps,
                "_model": "SymPy + Pint (কোড-ভিত্তিক)", "_level": lv}
    except Exception:
        return None
