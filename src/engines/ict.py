"""School-level ICT engine: computer basics, networks and safe digital habits."""
def _step(say, lines):
    return {"say": say, "text": "\n".join(lines), "note": ""}


def ict_lesson(topic, level="beginner"):
    text = (topic or "").lower()
    if any(term in text for term in ("কম্পিউটার", "computer", "হার্ডওয়্যার", "hardware", "সফটওয়্যার", "software")):
        title = "কম্পিউটারের মৌলিক অংশ"
        parts = [
            ("ইনপুট", "কীবোর্ড, মাউস ও মাইক্রোফোনের মতো যন্ত্র কম্পিউটারে তথ্য প্রবেশ করায়।"),
            ("প্রসেসিং", "CPU নির্দেশনা অনুসারে তথ্য প্রক্রিয়াকরণ করে।"),
            ("মেমোরি ও সংরক্ষণ", "RAM চলমান কাজের অস্থায়ী তথ্য ধরে; SSD বা HDD দীর্ঘমেয়াদে তথ্য সংরক্ষণ করে।"),
            ("আউটপুট", "মনিটর, প্রিন্টার ও স্পিকার প্রক্রিয়াজাত ফলাফল প্রকাশ করে।"),
            ("হার্ডওয়্যার ও সফটওয়্যার", "হার্ডওয়্যার হলো স্পর্শযোগ্য যন্ত্রাংশ; সফটওয়্যার হলো নির্দেশনা ও প্রোগ্রামের সমষ্টি।"),
        ]
    elif any(term in text for term in ("ইন্টারনেট", "internet", "নেটওয়ার্ক", "network", "সাইবার নিরাপত্তা", "cyber safety")):
        title = "ইন্টারনেট ও ডিজিটাল নিরাপত্তা"
        parts = [
            ("নেটওয়ার্ক", "একাধিক ডিভাইস তথ্য আদান-প্রদানের জন্য যুক্ত হলে নেটওয়ার্ক তৈরি হয়।"),
            ("ইন্টারনেট", "বিশ্বব্যাপী আন্তঃসংযুক্ত নেটওয়ার্কের সমষ্টি হলো ইন্টারনেট।"),
            ("ব্যক্তিগত তথ্য", "পাসওয়ার্ড, এককালীন কোড ও ব্যক্তিগত পরিচয়-তথ্য অপরিচিত কারও সঙ্গে ভাগ করা উচিত নয়।"),
            ("তথ্য যাচাই", "অজানা লিংক বা বার্তার দাবি বিশ্বাস করার আগে নির্ভরযোগ্য উৎসে যাচাই করতে হয়।"),
        ]
    else:
        return None
    steps = [_step("আজকের ICT পাঠ: " + title, [title])]
    for heading, detail in parts:
        steps.append(_step(heading + " কী?", [heading, detail]))
    steps.append(_step("মূল বিষয়গুলো একবার দেখে নাও।", [heading + ": " + detail for heading, detail in parts]))
    return {"title": title, "steps": steps, "_model": "ICTEngine", "_level": level}
