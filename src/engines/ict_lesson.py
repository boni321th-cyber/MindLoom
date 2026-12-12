import re

_BN_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _bn(value):
    return str(value).translate(_EN_TO_BN)


def binary_conversion_lesson(topic, level="beginner"):
    """Convert an explicitly labelled binary or decimal integer without model arithmetic."""
    text = str(topic or "").translate(_BN_TO_EN).strip().lower()
    if len(text) > 120:
        return None
    match = re.search(r"(?<![a-z0-9])([01]{1,16})(?:₂|\s*(?:binary|বাইনারি))(?![a-z])", text)
    if match:
        raw = match.group(1)
        value = int(raw, 2)
        direction = "binary_to_decimal"
        formula = f"({raw})₂ = " + " + ".join(f"{bit}×2^{power}" for power, bit in reversed(list(enumerate(raw)))) + f" = {value}"
        title = "দ্বিমিক থেকে দশমিক"
    else:
        match = re.search(r"(?<![a-z0-9])([0-9]{1,5})\s*(?:to|থেকে)\s*(?:binary|দ্বিমিক|বাইনারি)", text)
        if not match:
            return None
        value = int(match.group(1), 10)
        if value > 65535:
            return None
        raw = bin(value)[2:]
        direction = "decimal_to_binary"
        formula = f"{value} ÷ 2 করে ভাগশেষ পড়লে ({raw})₂"
        title = "দশমিক থেকে দ্বিমিক"
    result = f"উত্তর: {_bn(value)}₁₀" if direction == "binary_to_decimal" else f"উত্তর: ({raw})₂"
    steps = [
        {"say": "দ্বিমিক পদ্ধতিতে কেবল ০ ও ১ ব্যবহার করা হয়।", "text": title, "prev": "", "note": "ধারণা", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "প্রদত্ত সংখ্যাটি লিখে স্থানীয় মান অনুযায়ী হিসাব করি।", "text": "প্রদত্ত সংখ্যা: " + raw, "prev": title, "note": "ইনপুট", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "এবার রূপান্তরের নিয়ম প্রয়োগ করি।", "text": formula, "prev": "প্রদত্ত সংখ্যা: " + raw, "note": "হিসাব", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "রূপান্তরের ফলাফল পাওয়া গেল।", "text": result, "prev": formula, "note": "উত্তর", "graph": None, "hold": False, "answers": None, "more": None},
    ]
    return {"title": title + ": " + raw, "steps": steps, "_model": "Python integer conversion (deterministic)", "_level": level if level in ("beginner", "intermediate", "advanced") else "beginner"}


def logic_gate_lesson(topic, level="beginner"):
    """Evaluate common two-input logic gates or NOT for explicitly supplied Boolean inputs."""
    text = str(topic or "").strip().upper()
    if len(text) > 100:
        return None
    match = re.search(r"\b(AND|OR|XOR|NAND|NOR|NOT)\b\s*[:(]?\s*([01])(?:\s*[, ]\s*([01]))?", text)
    if not match:
        return None
    gate, a, b = match.group(1), int(match.group(2)), match.group(3)
    if gate == "NOT":
        if b is not None:
            return None
        result = 1 - a
        inputs, expression = f"A = {a}", f"NOT {a} = {result}"
    else:
        if b is None:
            return None
        b = int(b)
        inputs = f"A = {a}, B = {b}"
        operations = {"AND": a & b, "OR": a | b, "XOR": a ^ b, "NAND": 1 - (a & b), "NOR": 1 - (a | b)}
        result = operations[gate]
        expression = f"{gate}({a}, {b}) = {result}"
    meanings = {"AND": "দুই ইনপুটই ১ হলে আউটপুট ১", "OR": "যেকোনো একটি ইনপুট ১ হলে আউটপুট ১", "XOR": "দুটি ইনপুট ভিন্ন হলে আউটপুট ১", "NAND": "AND-এর বিপরীত আউটপুট", "NOR": "OR-এর বিপরীত আউটপুট", "NOT": "ইনপুটের বিপরীত মান"}
    steps = [
        {"say": "লজিক গেট বাইনারি ইনপুট নিয়ে নির্দিষ্ট নিয়মে আউটপুট দেয়।", "text": gate + " Gate", "prev": "", "note": "ধারণা", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "প্রথমে ইনপুটের মান লিখি।", "text": inputs, "prev": gate + " Gate", "note": "ইনপুট", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": meanings[gate] + "।", "text": meanings[gate], "prev": inputs, "note": "নিয়ম", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "নিয়ম প্রয়োগ করে আউটপুট নির্ণয় করি।", "text": expression, "prev": meanings[gate], "note": "আউটপুট", "graph": None, "hold": False, "answers": None, "more": None},
    ]
    return {"title": gate + " Logic Gate", "steps": steps, "_model": "Python Boolean logic (deterministic)", "_level": level if level in ("beginner", "intermediate", "advanced") else "beginner"}
