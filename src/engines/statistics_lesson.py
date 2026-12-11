import re

_BN_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_MEAN_WORDS = ("গাণিতিক গড়", "গড়", "গড়", "arithmetic mean", "mean")


def _format_number(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, float):
        rendered = f"{value:.4f}".rstrip("0").rstrip(".")
    else:
        rendered = str(value)
    return rendered.translate(_EN_TO_BN)


def _parse_values(topic):
    text = str(topic or "").translate(_BN_TO_EN)
    tokens = re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", text)
    if not tokens:
        normalized = text.lower()
        is_mean_topic = any(word in normalized for word in _MEAN_WORDS[:3]) or bool(re.search(r"\\barithmetic\\s+mean\\b|\\bmean\\b", normalized))
        return [2, 4, 7] if is_mean_topic else None
    if not 2 <= len(tokens) <= 5:
        return None
    values = [float(token) for token in tokens]
    if any(not (-1_000_000 <= value <= 1_000_000) for value in values):
        return None
    return values


def arithmetic_mean_lesson(topic, level="beginner"):
    """Create a verified arithmetic-mean lesson from two to five numeric observations."""
    values = _parse_values(topic)
    if values is None:
        return None

    lv = level if level in ("beginner", "intermediate", "advanced") else "beginner"
    total = sum(values)
    count = len(values)
    mean = total / count

    values_text = ", ".join(_format_number(v) for v in values)
    sum_text = " + ".join(_format_number(v) for v in values)
    mean_text = _format_number(mean)
    total_text = _format_number(total)
    count_text = _format_number(count)

    if lv == "beginner":
        opening = "গাণিতিক গড় মানে সব মানের মোট যোগফলকে মানের সংখ্যা দিয়ে ভাগ করা। সহজভাবে, মোট পরিমাণ সবার মধ্যে সমান ভাগ করলে প্রত্যেকে যত পায়, সেটাই গড়।"
    elif lv == "intermediate":
        opening = "গাণিতিক গড় একটি কেন্দ্রীয় প্রবণতার পরিমাপ। পর্যবেক্ষণগুলোর যোগফলকে মোট পর্যবেক্ষণসংখ্যা দিয়ে ভাগ করে এটি নির্ণয় করা হয়।"
    else:
        opening = "গাণিতিক গড় হলো পর্যবেক্ষণসমষ্টির arithmetic average। প্রতিটি পর্যবেক্ষণ সমান ওজন পায়; চরম মান থাকলে গড় সেদিকে সরে যেতে পারে।"

    steps = [
        {
            "say": opening,
            "text": "গাণিতিক গড় (Arithmetic Mean)",
            "prev": "",
            "note": "মূল ধারণা",
            "graph": None,
            "hold": False,
            "answers": None,
            "more": None,
        },
        {
            "say": "প্রথমে দেওয়া মানগুলো একসঙ্গে লিখি।",
            "text": f"প্রদত্ত মান: {values_text}",
            "prev": "গাণিতিক গড় (Arithmetic Mean)",
            "note": "উপাত্ত",
            "graph": None,
            "hold": False,
            "answers": None,
            "more": None,
        },
        {
            "say": "এবার সব মান যোগ করি।",
            "text": f"{sum_text} = {total_text}",
            "prev": f"প্রদত্ত মান: {values_text}",
            "note": "যোগফল",
            "graph": None,
            "hold": False,
            "answers": None,
            "more": None,
        },
        {
            "say": f"মোট {count_text}টি মান আছে। তাই যোগফলকে {count_text} দিয়ে ভাগ করব।",
            "text": f"মানের সংখ্যা = {count_text}",
            "prev": f"{sum_text} = {total_text}",
            "note": "পর্যবেক্ষণসংখ্যা",
            "graph": None,
            "hold": False,
            "answers": None,
            "more": None,
        },
        {
            "say": "যোগফলকে মানের সংখ্যা দিয়ে ভাগ করলে গাণিতিক গড় পাওয়া যায়।",
            "text": f"গড় = {total_text} ÷ {count_text} = {mean_text}",
            "prev": f"মানের সংখ্যা = {count_text}",
            "note": "সূত্র প্রয়োগ",
            "graph": None,
            "hold": False,
            "answers": None,
            "more": None,
        },
        {
            "say": f"সুতরাং এই উপাত্তগুলোর গাণিতিক গড় {mean_text}।",
            "text": f"উত্তর: গাণিতিক গড় = {mean_text}",
            "prev": f"গড় = {total_text} ÷ {count_text} = {mean_text}",
            "note": "চূড়ান্ত উত্তর",
            "graph": None,
            "hold": False,
            "answers": None,
            "more": None,
        },
    ]

    return {
        "title": "গাণিতিক গড়: " + values_text,
        "steps": steps,
        "_model": "Python arithmetic (deterministic)",
        "_level": lv,
    }
