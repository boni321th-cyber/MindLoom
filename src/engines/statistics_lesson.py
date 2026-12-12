import math
import re
from collections import Counter

_BN_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_WORDS = {
    "mean": ("গাণিতিক গড়", "গড়", "গড়", "arithmetic mean", "mean"),
    "median": ("মধ্যক", "median"),
    "mode": ("প্রচুরক", "mode"),
    "variance": ("ভেদাঙ্ক", "variance"),
    "std": ("প্রমিত বিচ্যুতি", "standard deviation"),
    "sample_variance": ("নমুনা ভেদাঙ্ক", "sample variance"),
    "sample_std": ("নমুনা প্রমিত বিচ্যুতি", "sample standard deviation"),
    "frequency": ("frequency table", "বারম্বারতা সারণি", "frequency distribution"),
    "grouped": ("grouped data", "শ্রেণিবদ্ধ উপাত্ত", "শ্রেণি ব্যবধান"),
}


def _fmt(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    rendered = f"{value:.4f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
    return rendered.translate(_EN_TO_BN)


def _numbers(text):
    normalized = str(text or "").translate(_BN_TO_EN)
    tokens = re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", normalized)
    if not 2 <= len(tokens) <= 100:
        return None
    try:
        values = [float(token) for token in tokens]
    except ValueError:
        return None
    if any(not math.isfinite(v) or abs(v) > 1_000_000 for v in values):
        return None
    return values


def _lesson(title, concept, formula, result, level, extra=None):
    steps = [
        {"say": concept, "text": title, "prev": "", "note": "মূল ধারণা", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "প্রথমে প্রদত্ত উপাত্ত ও প্রয়োজনীয় মানগুলো লিখি।", "text": extra or formula, "prev": title, "note": "উপাত্ত", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "এবার নির্দিষ্ট সূত্র প্রয়োগ করে হিসাব করি।", "text": formula, "prev": extra or title, "note": "সূত্র প্রয়োগ", "graph": None, "hold": False, "answers": None, "more": None},
        {"say": "হিসাবের ফলাফল: " + str(result), "text": "উত্তর: " + str(result), "prev": formula, "note": "ফলাফল", "graph": None, "hold": False, "answers": None, "more": None},
    ]
    return {"title": title, "steps": steps, "_model": "Python statistics (deterministic)", "_level": level if level in ("beginner", "intermediate", "advanced") else "beginner"}


def _kind(topic):
    t = str(topic or "").lower()
    if "sample standard deviation" in t or "নমুনা প্রমিত বিচ্যুতি" in t:
        return "sample_std"
    if "sample variance" in t or "নমুনা ভেদাঙ্ক" in t:
        return "sample_variance"
    if any(w in t for w in _WORDS["grouped"]):
        return "grouped"
    if any(w in t for w in _WORDS["frequency"]):
        return "frequency"
    for kind in ("std", "variance", "mode", "median", "mean"):
        if any(w in t for w in _WORDS[kind]):
            return kind
    return None


def _grouped_rows(topic):
    t = str(topic or "").translate(_BN_TO_EN)
    pairs = re.findall(r"(-?\d+(?:\.\d+)?)\s*[-–]\s*(-?\d+(?:\.\d+)?)\s*[:=]\s*(\d+)", t)
    if not 2 <= len(pairs) <= 30:
        return None
    rows = []
    previous_upper = None
    for low_s, high_s, freq_s in pairs:
        low, high, freq = float(low_s), float(high_s), int(freq_s)
        if not (math.isfinite(low) and math.isfinite(high) and low < high and 0 < freq <= 1_000_000):
            return None
        if previous_upper is not None and low < previous_upper:
            return None
        rows.append((low, high, freq))
        previous_upper = high
    return rows


def statistics_lesson(topic, level="beginner"):
    """Deterministic descriptive statistics, sample statistics and explicit frequency/grouped tables."""
    kind = _kind(topic)
    if kind is None:
        return None
    if kind == "grouped":
        rows = _grouped_rows(topic)
        if rows is None:
            return None
        total_f = sum(f for _, _, f in rows)
        weighted = sum(((lo + hi) / 2) * f for lo, hi, f in rows)
        mean = weighted / total_f
        table = ["শ্রেণি | মধ্যমান | বারম্বারতা | f×মধ্যমান"]
        table += [f"{_fmt(lo)}–{_fmt(hi)} | {_fmt((lo+hi)/2)} | {_fmt(f)} | {_fmt(((lo+hi)/2)*f)}" for lo, hi, f in rows]
        table += [f"Σf = {_fmt(total_f)}", f"Σ(f×মধ্যমান) = {_fmt(weighted)}"]
        formula = "শ্রেণিবদ্ধ গড় = Σ(f×মধ্যমান) ÷ Σf = " + _fmt(weighted) + " ÷ " + _fmt(total_f) + " = " + _fmt(mean)
        return _lesson("শ্রেণিবদ্ধ উপাত্তের গড়", "প্রতিটি শ্রেণির মধ্যমানকে তার বারম্বারতা দিয়ে গুণ করে মোট গুণফলকে মোট বারম্বারতা দিয়ে ভাগ করি।", formula, _fmt(mean), level, "\n".join(table))
    values = _numbers(topic)
    if values is None:
        return None
    counts = Counter(values)
    if kind == "frequency":
        table = ["মান | বারম্বারতা"] + [f"{_fmt(v)} | {_fmt(counts[v])}" for v in sorted(counts)]
        table += [f"মোট পর্যবেক্ষণ = {len(values)}"]
        return _lesson("বারম্বারতা সারণি", "প্রতিটি স্বতন্ত্র মান কতবার এসেছে তা গুনে সারণি তৈরি করি।", "\n".join(table), f"{len(values)}টি পর্যবেক্ষণ", level, "উপাত্ত: " + ", ".join(map(_fmt, values)))
    n = len(values)
    mean = sum(values) / n
    if kind == "mean":
        result = mean
        formula = f"গড় = ({' + '.join(map(_fmt, values))}) ÷ {n} = {_fmt(result)}"
        title, concept = "গাণিতিক গড় (Arithmetic Mean)", "সব মানের যোগফলকে মোট মানের সংখ্যা দিয়ে ভাগ করলে গাণিতিক গড় পাওয়া যায়।"
    elif kind == "median":
        ordered = sorted(values)
        result = ordered[n // 2] if n % 2 else (ordered[n//2 - 1] + ordered[n//2]) / 2
        formula = "সাজানো উপাত্ত: " + ", ".join(map(_fmt, ordered)) + "\nমধ্যক = " + _fmt(result)
        title, concept = "মধ্যক (Median)", "উপাত্ত সাজালে মাঝের মানটি মধ্যক; জোড় সংখ্যক মান হলে মাঝের দুইটির গড় নিই।"
    elif kind == "mode":
        high = max(counts.values())
        modes = sorted(v for v, c in counts.items() if c == high)
        if high == 1:
            return None
        result = ", ".join(map(_fmt, modes))
        formula = "বারম্বারতা: " + "; ".join(f"{_fmt(v)} → {counts[v]}" for v in sorted(counts)) + "\nপ্রচুরক = " + result
        title, concept = "প্রচুরক (Mode)", "সর্বাধিক বার আসা মান বা মানগুলোই প্রচুরক।"
        return _lesson(title, concept, formula, result, level, "উপাত্ত: " + ", ".join(map(_fmt, values)))
    elif kind in ("variance", "std", "sample_variance", "sample_std"):
        sample = kind.startswith("sample")
        if sample and n < 2:
            return None
        divisor = n - 1 if sample else n
        variance = sum((v - mean) ** 2 for v in values) / divisor
        result = math.sqrt(variance) if kind.endswith("std") else variance
        label = "নমুনা" if sample else "জনসমষ্টি"
        title = label + (" প্রমিত বিচ্যুতি" if kind.endswith("std") else " ভেদাঙ্ক")
        formula = f"{label} ভেদাঙ্ক = Σ(x − গড়)² ÷ {'(n−1)' if sample else 'n'} = {_fmt(variance)}"
        if kind.endswith("std"):
            formula += "\nপ্রমিত বিচ্যুতি = √" + _fmt(variance) + " = " + _fmt(result)
        concept = "বিচ্যুতির বর্গের যোগফলকে " + ("n−1" if sample else "n") + " দিয়ে ভাগ করি।"
    else:
        return None
    return _lesson(title, concept, formula, _fmt(result), level, "উপাত্ত: " + ", ".join(map(_fmt, values)))


def arithmetic_mean_lesson(topic, level="beginner"):
    return statistics_lesson(topic, level) if _kind(topic) in (None, "mean") else None
