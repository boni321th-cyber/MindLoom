"""Deterministic school-level statistics engine (mean, median, mode, range)."""
import re
from collections import Counter
from statistics import mean, median, multimode


def _numbers(topic):
    topic = (topic or "").translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    raw = re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", topic or "")
    values = [float(item) for item in raw]
    return values if len(values) >= 2 else None


def _fmt(value):
    return str(int(value)) if float(value).is_integer() else f"{value:.4g}"


def statistics_lesson(topic, level="beginner"):
    values = _numbers(topic)
    if values is None:
        return None
    ordered = sorted(values)
    avg, mid = mean(values), median(values)
    modes = multimode(values)
    counts = Counter(values)
    mode_text = ", ".join(_fmt(x) for x in modes) if len(modes) < len(set(values)) else "প্রচুরক নেই (সব মানের বারম্বারতা সমান)"
    lines = [
        "প্রদত্ত উপাত্ত: " + ", ".join(_fmt(x) for x in values),
        "ঊর্ধ্বক্রমে: " + ", ".join(_fmt(x) for x in ordered),
        f"গড় = যোগফল ÷ মোট মান = {_fmt(sum(values))} ÷ {len(values)} = {_fmt(avg)}",
        f"মধ্যক = সাজানো উপাত্তের মাঝের মান = {_fmt(mid)}",
        f"প্রচুরক = সবচেয়ে বেশি বার আসা মান: {mode_text}",
        f"পরিসর = বৃহত্তম − ক্ষুদ্রতম = {_fmt(max(values))} − {_fmt(min(values))} = {_fmt(max(values)-min(values))}",
    ]
    steps = [
        {"say": "প্রথমে উপাত্তগুলো দেখি।", "text": lines[0], "note": "প্রতিটি সংখ্যা একটি পর্যবেক্ষণ।"},
        {"say": "মধ্যক বের করতে উপাত্ত সাজাই।", "text": lines[1]},
        {"say": "সব মান যোগ করে মোট মানের সংখ্যা দিয়ে ভাগ করলে গড় পাওয়া যায়।", "text": lines[2]},
        {"say": "সাজানো উপাত্তের মাঝের অবস্থান থেকে মধ্যক নির্ণয় করি।", "text": lines[3]},
        {"say": "যে মান সবচেয়ে বেশি বার আসে সেটিই প্রচুরক।", "text": lines[4]},
        {"say": "সর্বোচ্চ ও সর্বনিম্ন মানের পার্থক্য হলো পরিসর।", "text": lines[5]},
    ]
    return {"title": "পরিসংখ্যান: কেন্দ্রীয় প্রবণতা ও বিস্তার", "steps": steps, "_model": "StatisticsEngine", "_level": level}
