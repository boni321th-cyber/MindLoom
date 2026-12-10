"""School-level economics engine for scarcity, opportunity cost and demand/supply."""
def _step(say, lines):
    return {"say": say, "text": "\n".join(lines), "note": ""}


def economics_lesson(topic, level="beginner"):
    text = (topic or "").lower()
    if any(term in text for term in ("চাহিদা", "demand", "যোগান", "জোগান", "supply", "বাজার")):
        title = "চাহিদা ও যোগান"
        parts = [
            ("চাহিদা", "নির্দিষ্ট সময়ে বিভিন্ন দামে ক্রেতারা যে পরিমাণ পণ্য কিনতে ইচ্ছুক ও সক্ষম, তাকে চাহিদা বলে।"),
            ("চাহিদার সূত্র", "অন্যান্য বিষয় অপরিবর্তিত থাকলে দাম বাড়লে সাধারণত চাহিদার পরিমাণ কমে; দাম কমলে বাড়ে।"),
            ("যোগান", "নির্দিষ্ট সময়ে বিভিন্ন দামে বিক্রেতারা যে পরিমাণ পণ্য বিক্রি করতে ইচ্ছুক ও সক্ষম, তাকে যোগান বলে।"),
            ("যোগানের সূত্র", "অন্যান্য বিষয় অপরিবর্তিত থাকলে দাম বাড়লে সাধারণত যোগানের পরিমাণ বাড়ে।"),
            ("বাজারের ভারসাম্য", "যে দামে চাহিদার পরিমাণ ও যোগানের পরিমাণ সমান হয়, তাকে ভারসাম্য দাম বলে।"),
        ]
    elif any(term in text for term in ("দুষ্প্রাপ্য", "scarcity", "সুযোগ ব্যয়", "opportunity cost", "সম্পদ")):
        title = "দুষ্প্রাপ্যতা ও সুযোগ ব্যয়"
        parts = [
            ("দুষ্প্রাপ্যতা", "মানুষের চাহিদা অসীম হলেও সম্পদ সীমিত; তাই সব চাহিদা একসঙ্গে পূরণ করা যায় না।"),
            ("নির্বাচন", "সীমিত সম্পদ থেকে কোন বিকল্পটি বেছে নেওয়া হবে, তা সিদ্ধান্তের বিষয়।"),
            ("সুযোগ ব্যয়", "একটি বিকল্প বেছে নেওয়ার কারণে ত্যাগ করা পরবর্তী সেরা বিকল্পের মূল্যই সুযোগ ব্যয়।"),
            ("উদাহরণ", "এক ঘণ্টা পড়াশোনা করলে সেই সময়ে অন্য যে সেরা কাজটি করা যেত, সেটি ত্যাগের মূল্য সুযোগ ব্যয় বোঝাতে পারে।"),
        ]
    else:
        return None
    steps = [_step("আজকের অর্থনীতির বিষয় " + title + "।", [title])]
    for heading, detail in parts:
        steps.append(_step(heading + " বুঝে নিই।", [heading, detail]))
    steps.append(_step("সারাংশ", [heading + ": " + detail for heading, detail in parts]))
    return {"title": title, "steps": steps, "_model": "EconomicsEngine", "_level": level}
