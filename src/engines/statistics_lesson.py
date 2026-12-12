import math
import re

_BN_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_MEAN_WORDS = ("গাণিতিক গড়", "গড়", "গড়", "arithmetic mean", "mean")
_MEDIAN_WORDS = ("মধ্যক", "median")
_MODE_WORDS = ("প্রচুরক", "mode")
_VARIANCE_WORDS = ("ভেদাঙ্ক", "variance")
_STD_WORDS = ("প্রমিত বিচ্যুতি", "standard deviation", "standard deviation")


def _format_number(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    rendered = f"{value:.4f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
    return rendered.translate(_EN_TO_BN)


def _parse_values(topic, minimum=2, maximum=20):
    text = str(topic or "").translate(_BN_TO_EN)
    tokens = re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", text)
    if not tokens:
        return None
    if not minimum <= len(tokens) <= maximum:
        return None
    values = [float(token) for token in tokens]
    if any(not math.isfinite(v) or abs(v) > 1_000_000 for v in values):
        return None
    return values


def _lesson(title, concept, values, formula, result, explanation, level):
    values_text = ", ".join(_format_number(v) for v in values)
    steps = [
        {"say": concept, "text": title, "prev": "", "note": "মূল ধারণা", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "প্রথমে উপাত্তগুলো সাজিয়ে বা একত্রে লিখি।", "text": "প্রদত্ত উপাত্ত: " + values_text, "prev": title, "note": "উপাত্ত", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": explanation, "text": formula, "prev": "প্রদত্ত উপাত্ত: " + values_text, "note": "সূত্র প্রয়োগ", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "হিসাব অনুযায়ী ফলাফল পাওয়া গেল " + _format_number(result) + "।", "text": "উত্তর: " + _format_number(result), "prev": formula, "note": "ফলাফল", "graph": None, "hold": False, "answers": None, "more": None},
    ]
    return {"title": title + ": " + values_text, "steps": steps, "_model": "Python statistics (deterministic)", "_level": level if level in ("beginner", "intermediate", "advanced") else "beginner"}


def _topic_kind(topic):
    t = str(topic or "").lower()
    if any(w in t for w in _STD_WORDS[:2]) or "standard deviation" in t:
        return "std"
    if any(w in t for w in _VARIANCE_WORDS) or "variance" in t:
        return "variance"
    if any(w in t for w in _MODE_WORDS) or re.search(r"\bmode\b", t):
        return "mode"
    if any(w in t for w in _MEDIAN_WORDS) or re.search(r"\bmedian\b", t):
        return "median"
    if any(w in t for w in _MEAN_WORDS[:3]) or re.search(r"\barithmetic\s+mean\b|\bmean\b", t):
        return "mean"
    return None


def statistics_lesson(topic, level="beginner"):
    """Create deterministic descriptive-statistics lessons from an explicit numeric data set."""
    kind = _topic_kind(topic)
    values = _parse_values(topic)
    if kind is None or values is None:
        # The original preset mean topic remains usable without explicit observations.
        if kind == "mean" and not re.search(r"(?<![A-Za-z])[-+]?\d", str(topic or "").translate(_BN_TO_EN)):
            values = [2, 4, 7]
        else:
            return None

    if kind == "mean":
        result = sum(values) / len(values)
        return _lesson("গাণিতিক গড় (Arithmetic Mean)", "সব মানের যোগফলকে মোট মানের সংখ্যা দিয়ে ভাগ করলে গাণিতিক গড় পাওয়া যায়।", values,
                       f"গড় = ({' + '.join(_format_number(v) for v in values)}) ÷ {len(values)} = {_format_number(result)}",
                       result, "যোগফলকে পর্যবেক্ষণের সংখ্যা দিয়ে ভাগ করি।", level)
    if kind == "median":
        ordered = sorted(values)
        n = len(ordered)
        result = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
        formula = "সাজানো উপাত্ত: " + ", ".join(_format_number(v) for v in ordered) + "\nমধ্যক = " + _format_number(result)
        return _lesson("মধ্যক (Median)", "উপাত্ত ছোট থেকে বড় সাজালে মাঝের মানটি মধ্যক। মানের সংখ্যা জোড় হলে মাঝের দুইটির গড় নিতে হয়।", values, formula, result, "উপাত্ত সাজিয়ে মাঝের মান বা মাঝের দুই মানের গড় নিই।", level)
    if kind == "mode":
        counts = {v: values.count(v) for v in set(values)}
        highest = max(counts.values())
        modes = sorted(v for v, count in counts.items() if count == highest)
        if highest == 1:
            return None
        result_text = ", ".join(_format_number(v) for v in modes)
        formula = "বারম্বারতা: " + "; ".join(_format_number(v) + " → " + str(counts[v]) for v in sorted(counts)) + "\nপ্রচুরক = " + result_text
        return _lesson("প্রচুরক (Mode)", "যে মানটি সবচেয়ে বেশি বার আসে, সেটিই প্রচুরক। একাধিক মান সমান সর্বোচ্চ বার এলে একাধিক প্রচুরক থাকতে পারে।", values, formula, modes[0], "প্রতিটি মান কতবার এসেছে তা গুনি; সর্বোচ্চ বার আসা মানটি প্রচুরক।", level)
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    if kind == "variance":
        formula = f"জনসমষ্টির ভেদাঙ্ক = Σ(x − গড়)² ÷ n = {_format_number(variance)}"
        return _lesson("জনসমষ্টির ভেদাঙ্ক (Population Variance)", "প্রতিটি মান গড় থেকে কত দূরে, সেই বিচ্যুতির বর্গের গড় হলো জনসমষ্টির ভেদাঙ্ক।", values, formula, variance, "প্রথমে গড় বের করি, তারপর প্রতিটি মানের বিচ্যুতির বর্গের গড় নিই।", level)
    result = math.sqrt(variance)
    formula = f"প্রমিত বিচ্যুতি = √ভেদাঙ্ক = √{_format_number(variance)} = {_format_number(result)}"
    return _lesson("জনসমষ্টির প্রমিত বিচ্যুতি (Population Standard Deviation)", "প্রমিত বিচ্যুতি উপাত্তের মানগুলো গড়ের চারপাশে কতটা ছড়ানো তা বোঝায়। এখানে জনসমষ্টির সূত্র ব্যবহার করা হয়েছে।", values, formula, result, "আগে জনসমষ্টির ভেদাঙ্ক বের করি, তারপর তার বর্গমূল নিই।", level)


# Backward-compatible public function used by the existing lesson service.
def arithmetic_mean_lesson(topic, level="beginner"):
    if _topic_kind(topic) not in (None, "mean"):
        return None
    return statistics_lesson(topic, level)
