"""Dependency-free school-level electronics lesson engine."""
def electronics_lesson(topic, level="beginner"):
    t = (topic or "").lower()
    if not any(k in t for k in ("ওহম", "ohm", "বিদ্যুৎ", "current", "voltage", "resistance", "রোধ", "বর্তনী", "circuit")):
        return None
    parts = [
        ("বর্তনী", "বিদ্যুৎ প্রবাহের জন্য বন্ধ পরিবাহী পথকে বৈদ্যুতিক বর্তনী বলে।"),
        ("ভোল্টেজ", "বিভব পার্থক্য চার্জকে চলার জন্য শক্তি প্রদান করে; একক ভোল্ট (V)।"),
        ("কারেন্ট", "প্রতি সেকেন্ডে প্রবাহিত বৈদ্যুতিক চার্জের পরিমাণকে তড়িৎ প্রবাহ বলে; একক অ্যাম্পিয়ার (A)।"),
        ("রোধ", "পরিবাহকের যে ধর্ম তড়িৎ প্রবাহে বাধা দেয় তাকে রোধ বলে; একক ওহম (Ω)।"),
        ("ওহমের সূত্র", "তাপমাত্রা অপরিবর্তিত থাকলে V = I × R। তাই I = V/R এবং R = V/I।"),
        ("নিরাপত্তা", "বাস্তব বৈদ্যুতিক সরঞ্জাম নিয়ে পরীক্ষা নয়; শেখার জন্য কম-ভোল্টেজের সিমুলেশন ব্যবহার করো।"),
    ]
    return {
        "title": "বৈদ্যুতিক বর্তনী ও ওহমের সূত্র",
        "steps": [
            {"say": name, "text": text, "note": "", "graph": None, "hold": False}
            for name, text in parts
        ],
        "_model": "ElectronicsLesson",
        "_level": level,
    }
