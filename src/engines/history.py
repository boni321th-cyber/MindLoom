"""School-level Bangladesh history lessons using a small curated timeline."""
def _step(say, lines):
    return {"say": say, "text": "\n".join(lines), "note": ""}


def history_lesson(topic, level="beginner"):
    text = (topic or "").lower()
    if not any(term in text for term in ("মুক্তিযুদ্ধ", "১৯৭১", "স্বাধীনতা", "liberation war", "1971")):
        return None
    events = [
        ("ঐতিহাসিক প্রেক্ষাপট", "ভাষা আন্দোলন, স্বাধিকার আন্দোলন ও রাজনৈতিক অধিকার প্রতিষ্ঠার দাবির ধারাবাহিকতায় স্বাধীনতার সংগ্রাম গড়ে ওঠে।"),
        ("৭ মার্চ ১৯৭১", "রেসকোর্স ময়দানে বঙ্গবন্ধু শেখ মুজিবুর রহমানের ঐতিহাসিক ভাষণ মুক্তির সংগ্রামে জনগণকে দিকনির্দেশনা দেয়।"),
        ("২৬ মার্চ ১৯৭১", "বাংলাদেশের স্বাধীনতার ঘোষণা ও মুক্তিযুদ্ধের সূচনা এই দিনের সঙ্গে স্মরণ করা হয়।"),
        ("মুক্তিযুদ্ধ", "দেশের মানুষ বিভিন্নভাবে মুক্তিযুদ্ধে অংশ নেন; স্বাধীন বাংলা বেতার কেন্দ্র, শরণার্থী সহায়তা ও আন্তর্জাতিক জনমতও গুরুত্বপূর্ণ ভূমিকা রাখে।"),
        ("১৬ ডিসেম্বর ১৯৭১", "পাকিস্তানি বাহিনীর আত্মসমর্পণের মধ্য দিয়ে বাংলাদেশ চূড়ান্ত বিজয় অর্জন করে।"),
    ]
    steps = [_step("আজকের পাঠ বাংলাদেশের মুক্তিযুদ্ধের ধারাবাহিকতা নিয়ে।", ["১৯৭১ সালের মুক্তিযুদ্ধ"])]
    for title, detail in events:
        lines = [title, detail]
        if level == "advanced":
            lines.append("ঘটনাটির কারণ, প্রভাব ও পরবর্তী ইতিহাসের সঙ্গে সম্পর্ক ব্যাখ্যা করো।")
        steps.append(_step(title + " কেন গুরুত্বপূর্ণ?", lines))
    steps.append(_step("মূল ধারাবাহিকতা মনে রাখো।", [title + ": " + detail for title, detail in events]))
    return {"title": "বাংলাদেশের মুক্তিযুদ্ধ: ১৯৭১", "steps": steps, "_model": "HistoryEngine", "_level": level}
