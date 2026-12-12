import re

_BN_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _lesson(title, concept, input_text, formula, result, level):
    steps = [
        {"say": concept, "text": title, "prev": "", "note": "ধারণা", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "প্রদত্ত ইনপুট লিখি।", "text": input_text, "prev": title, "note": "ইনপুট", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "নিয়ম প্রয়োগ করি।", "text": formula, "prev": input_text, "note": "হিসাব", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "ফলাফল পাওয়া গেল।", "text": "উত্তর: " + str(result), "prev": formula, "note": "উত্তর", "graph": None, "hold": False, "answers": None, "more": None},
    ]
    return {"title": title, "steps": steps, "_model": "Python integer/Boolean logic (deterministic)", "_level": level if level in ("beginner", "intermediate", "advanced") else "beginner"}


def _format(value):
    return str(value).translate(_EN_TO_BN)


def binary_conversion_lesson(topic, level="beginner"):
    """Convert explicitly labelled binary, octal, decimal or hexadecimal integers."""
    text = str(topic or "").translate(_BN_TO_EN).strip().lower()
    if len(text) > 120:
        return None
    patterns = [
        (r"(?<![a-z0-9])([01]{1,16})(?:₂|\s*(?:binary|দ্বিমিক|বাইনারি)(?![a-z]))", 2, "দ্বিমিক"),
        (r"(?<![a-z0-9])([0-7]{1,16})\s*(?:₈|octal|অক্টাল)", 8, "অক্টাল"),
        (r"(?<![a-z0-9])([0-9a-f]{1,12})\s*(?:₁₆|hex|hexadecimal|হেক্সাডেসিমাল)", 16, "হেক্সাডেসিমাল"),
    ]
    for pattern, base, label in patterns:
        match = re.search(pattern, text)
        if match:
            raw = match.group(1)
            value = int(raw, base)
            return _lesson(label + " থেকে দশমিক", "প্রতিটি অঙ্কের স্থানীয় মান সংশ্লিষ্ট ভিত্তির ঘাত দিয়ে গুণ করে যোগ করি।",
                           raw + " (base " + str(base) + ")", f"({raw})_{base} = {value}", _format(value) + "₁₀", level)
    match = re.search(r"(?<![a-z0-9])([0-9]{1,5})\s*(?:to|থেকে)\s*(binary|দ্বিমিক|বাইনারি|octal|অক্টাল|hex|hexadecimal|হেক্সাডেসিমাল)", text)
    if not match:
        return None
    value = int(match.group(1))
    if value > 65535:
        return None
    target = match.group(2)
    base, label = (2, "দ্বিমিক") if target in ("binary", "দ্বিমিক", "বাইনারি") else ((8, "অক্টাল") if target in ("octal", "অক্টাল") else (16, "হেক্সাডেসিমাল"))
    converted = format(value, "b" if base == 2 else ("o" if base == 8 else "X"))
    base_subscript = {2: "₂", 8: "₈", 16: "₁₆"}[base]
    return _lesson("দশমিক থেকে " + label, "প্রদত্ত দশমিক সংখ্যাকে লক্ষ্য ভিত্তি দিয়ে বারবার ভাগ করি এবং ভাগশেষ উল্টো দিক থেকে পড়ি।",
                   _format(value) + "₁₀", f"{value} ÷ {base} করে ভাগশেষ পড়লে {converted}", "(" + converted + ")" + base_subscript, level)


def binary_arithmetic_lesson(topic, level="beginner"):
    text = str(topic or "").translate(_BN_TO_EN).strip().lower()
    if len(text) > 100:
        return None
    match = re.search(r"(?<![01])([01]{1,16})\s*([+\-×*/])\s*([01]{1,16})\s*(?:binary|দ্বিমিক|বাইনারি)?", text)
    if not match:
        return None
    a, op, b = int(match.group(1), 2), match.group(2), int(match.group(3), 2)
    if op == "/" and (b == 0 or a % b != 0):
        return None
    if op == "+": value = a + b
    elif op == "-":
        if a < b: return None
        value = a - b
    elif op == "×": value = a * b
    elif op == "*": value = a * b
    elif op == "/":
        if b == 0 or a % b: return None
        value = a // b
    else: return None
    return _lesson("দ্বিমিক গাণিতিক ক্রিয়া", "দ্বিমিক যোগ, বিয়োগ, গুণ বা ভাগে কেবল ০ ও ১ ব্যবহৃত হয়।",
                   match.group(1) + " " + op + " " + match.group(3), f"{a} {op} {b} (দশমিক মান) = {value}",
                   "(" + format(value, "b") + ")₂", level)


def logic_gate_lesson(topic, level="beginner"):
    """Evaluate two-input gates, unary NOT, or return a complete truth table."""
    text = str(topic or "").strip().upper()
    if len(text) > 120:
        return None
    match = re.search(r"\b(AND|OR|XOR|NAND|NOR|NOT)\b\s*[:(]?\s*([01])(?:\s*[, ]\s*([01]))?", text)
    if match:
        gate, a, b = match.group(1), int(match.group(2)), match.group(3)
        if gate == "NOT":
            if b is not None: return None
            result, inputs, expression = 1 - a, f"A = {a}", f"NOT {a} = {1-a}"
        else:
            if b is None: return None
            b = int(b)
            ops = {"AND": a & b, "OR": a | b, "XOR": a ^ b, "NAND": 1-(a&b), "NOR": 1-(a|b)}
            result, inputs, expression = ops[gate], f"A = {a}, B = {b}", f"{gate}({a}, {b}) = {ops[gate]}"
        meanings = {"AND":"দুই ইনপুটই ১ হলে ১", "OR":"যেকোনো একটি ১ হলে ১", "XOR":"ইনপুট দুটি ভিন্ন হলে ১", "NAND":"AND-এর বিপরীত", "NOR":"OR-এর বিপরীত", "NOT":"ইনপুটের বিপরীত"}
        return _lesson(gate + " Logic Gate", meanings[gate], inputs, expression, result, level)
    table_match = re.search(r"\b(AND|OR|XOR|NAND|NOR|XNOR)\b.*\b(TRUTH TABLE|TABLE|সত্যক সারণি|সারণি)\b", text)
    if not table_match:
        return None
    gate = table_match.group(1)
    fn = {"AND":lambda a,b:a&b, "OR":lambda a,b:a|b, "XOR":lambda a,b:a^b,
          "NAND":lambda a,b:1-(a&b), "NOR":lambda a,b:1-(a|b), "XNOR":lambda a,b:1-(a^b)}[gate]
    rows = [f"{a} | {b} | {fn(a,b)}" for a,b in ((0,0),(0,1),(1,0),(1,1))]
    return _lesson(gate + " Gate Truth Table", "চারটি সম্ভাব্য ইনপুট জোড়ার আউটপুট একসঙ্গে দেখাই।",
                   "A | B | Output", "A | B | Output\n" + "\n".join(rows), "\n".join(rows), level)
