"""Deterministic Biology lesson engine for core school-level concepts.

The engine is intentionally dependency-free and returns the shared lesson payload.
"""


def _step(say, lines, note=""):
    return {"say": say, "text": "\n".join(lines), "note": note, "graph": None, "hold": False}


_TOPICS = {
    "cell": {
        "title": "কোষের গঠন ও কাজ",
        "intro": "কোষ হলো জীবদেহের গঠন ও কাজের মৌলিক একক।",
        "parts": [
            ("কোষঝিল্লি", "কোষের ভেতর ও বাইরের পদার্থের আদান-প্রদান নিয়ন্ত্রণ করে।"),
            ("সাইটোপ্লাজম", "কোষের ভেতরের জেলির মতো অংশ; এখানে বহু কোষীয় কাজ ঘটে।"),
            ("নিউক্লিয়াস", "DNA ধারণ করে এবং কোষের কার্যক্রম নিয়ন্ত্রণে ভূমিকা রাখে।"),
            ("মাইটোকন্ড্রিয়া", "কোষীয় শ্বসনের মাধ্যমে ব্যবহারযোগ্য শক্তি উৎপাদনে সাহায্য করে।"),
        ],
        "summary": "কোষঝিল্লি সীমানা ও নিয়ন্ত্রণ, সাইটোপ্লাজম বিক্রিয়ার স্থান, নিউক্লিয়াস নির্দেশনা এবং মাইটোকন্ড্রিয়া শক্তি উৎপাদনে ভূমিকা রাখে।",
    },
    "photosynthesis": {
        "title": "সালোকসংশ্লেষণ",
        "intro": "সবুজ উদ্ভিদ আলোশক্তি ব্যবহার করে কার্বন ডাই-অক্সাইড ও পানি থেকে গ্লুকোজ তৈরি করে এবং অক্সিজেন ছাড়ে।",
        "parts": [
            ("আলোকশক্তি", "ক্লোরোফিল আলো শোষণ করে; আলো-নির্ভর ধাপে শক্তি রাসায়নিক শক্তিতে রূপান্তরিত হয়।"),
            ("পানি", "শিকড় থেকে পানি পাতায় পৌঁছায়; আলোক-নির্ভর বিক্রিয়ায় পানি ব্যবহৃত হয়।"),
            ("কার্বন ডাই-অক্সাইড", "পাতার পত্ররন্ধ্র দিয়ে প্রবেশ করে এবং কার্বন স্থিরীকরণে ব্যবহৃত হয়।"),
            ("গ্লুকোজ ও অক্সিজেন", "গ্লুকোজে রাসায়নিক শক্তি সঞ্চিত হয়; অক্সিজেন উপজাত হিসেবে নির্গত হয়।"),
        ],
        "summary": "সালোকসংশ্লেষণ খাদ্যশৃঙ্খলের শক্তির ভিত্তি গড়ে এবং বায়ুমণ্ডলে অক্সিজেন যোগ করে।",
    },
    "ecosystem": {
        "title": "বাস্তুতন্ত্র",
        "intro": "জীব ও তাদের অজীব পরিবেশের পারস্পরিক ক্রিয়ায় বাস্তুতন্ত্র গঠিত হয়।",
        "parts": [
            ("উৎপাদক", "সবুজ উদ্ভিদ আলোকসংশ্লেষণের মাধ্যমে নিজের খাদ্য তৈরি করে।"),
            ("খাদক", "প্রাণী উদ্ভিদ বা অন্য প্রাণী খেয়ে শক্তি পায়।"),
            ("বিয়োজক", "ব্যাকটেরিয়া ও ছত্রাক মৃত জৈব পদার্থ ভেঙে পুষ্টি পরিবেশে ফিরিয়ে দেয়।"),
            ("শক্তিপ্রবাহ", "শক্তি খাদ্যশৃঙ্খলে একমুখীভাবে প্রবাহিত হয়; প্রতিটি স্তরে কিছু শক্তি তাপ হিসেবে ছড়িয়ে পড়ে।"),
        ],
        "summary": "উৎপাদক, খাদক ও বিয়োজক পরস্পর নির্ভরশীল; পদার্থ পুনঃচক্রায়িত হলেও শক্তি একমুখীভাবে প্রবাহিত হয়।",
    },
    "respiration": {
        "title": "কোষীয় শ্বসন",
        "intro": "কোষীয় শ্বসনে খাদ্য অণুর রাসায়নিক শক্তি ATP-তে রূপান্তরিত হয়।",
        "parts": [
            ("গ্লাইকোলাইসিস", "সাইটোপ্লাজমে গ্লুকোজ ভেঙে পাইরুভেট তৈরি হয় এবং অল্প ATP উৎপন্ন হয়।"),
            ("অক্সিজেনের ভূমিকা", "বায়বীয় শ্বসনে অক্সিজেন শেষ ইলেকট্রন গ্রাহক হিসেবে কাজ করে।"),
            ("মাইটোকন্ড্রিয়া", "পাইরুভেটের পরবর্তী জারণ ও ইলেকট্রন পরিবহন শৃঙ্খলে অধিকাংশ ATP উৎপন্ন হয়।"),
            ("ফলাফল", "বায়বীয় শ্বসনে কার্বন ডাই-অক্সাইড, পানি ও ATP তৈরি হয়।"),
        ],
        "summary": "কোষীয় শ্বসন কোষের কাজ চালানোর জন্য ATP সরবরাহ করে।",
    },
}


def _match(topic):
    text = (topic or "").lower()
    # Match specific phrases before the broad "কোষ" token so cellular
    # respiration is not incorrectly classified as cell structure.
    groups = {
        "respiration": ("cellular respiration", "respiration", "কোষীয় শ্বসন", "কোষীয় শ্বসন", "শ্বসন"),
        "photosynthesis": ("photosynthesis", "সালোকসংশ্লেষণ", "প্রকাশ সংশ্লেষণ"),
        "ecosystem": ("ecosystem", "বাস্তুতন্ত্র", "খাদ্যশৃঙ্খল", "খাদ্য জাল"),
        "cell": ("cell structure", "cell", "কোষের গঠন", "নিউক্লিয়াস", "নিউক্লিয়াস", "কোষ"),
    }
    for key, terms in groups.items():
        if any(term in text for term in terms):
            return key
    return None


def biology_lesson(topic, level="beginner"):
    key = _match(topic)
    if not key:
        return None
    data = _TOPICS[key]
    level = level if level in {"beginner", "intermediate", "advanced"} else "beginner"
    steps = [_step(data["intro"], [data["title"]])]
    for heading, detail in data["parts"]:
        lines = [heading, detail]
        if level == "advanced":
            lines.append("নিজের ভাষায় এই অংশের সঙ্গে অন্য অংশের সম্পর্ক ব্যাখ্যা করো।")
        steps.append(_step(heading + " কীভাবে কাজ করে?", lines))
    steps.append(_step("মূল ধারণাটি মনে রাখো।", [data["summary"]]))
    return {"title": data["title"], "steps": steps, "_model": "BiologyEngine", "_level": level}
