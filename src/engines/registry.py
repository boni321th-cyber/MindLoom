"""Single source of truth for supported MindLoom subjects and UI defaults."""

SUBJECTS = {
    "math": {"label": "গণিত (Math)", "engine": "mathematics", "default_topic": "y = x² - 3x + 2"},
    "physics": {"label": "পদার্থবিজ্ঞান (Physics)", "engine": "physics", "default_topic": "20 m/s বেগে 30° কোণে ছোড়া বল"},
    "chemistry": {"label": "রসায়ন (Chemistry)", "engine": "chemistry", "default_topic": "H2 + O2 -> H2O"},
    "biology": {"label": "জীববিজ্ঞান (Biology)", "engine": "biology", "default_topic": "কোষের গঠন"},
    "statistics": {"label": "পরিসংখ্যান (Statistics)", "engine": "statistics", "default_topic": "গড়, মধ্যক ও প্রচুরক"},
    "geography": {"label": "ভূগোল ও পরিবেশ (Geography)", "engine": "geography", "default_topic": "জলবায়ু পরিবর্তন"},
    "history": {"label": "ইতিহাস (History)", "engine": "history", "default_topic": "১৯৭১ সালের মুক্তিযুদ্ধ"},
    "economics": {"label": "অর্থনীতি (Economics)", "engine": "economics", "default_topic": "চাহিদা ও যোগান"},
    "computer": {"label": "কম্পিউটার ও ICT", "engine": "ict", "default_topic": "কম্পিউটারের মৌলিক অংশ"},
    "english": {"label": "ইংরেজি (English)", "engine": "language", "default_topic": "Parts of speech"},
    "bangla": {"label": "বাংলা (Bangla)", "engine": "language", "default_topic": "বাংলা ব্যাকরণ"},
    "science": {"label": "সাধারণ বিজ্ঞান (Science)", "engine": "concepts", "default_topic": "সালোকসংশ্লেষণ"},
    "astronomy": {"label": "জ্যোতির্বিজ্ঞান (Astronomy)", "engine": "astronomy", "default_topic": "সৌরজগৎ ও গ্রহ"},
    "electronics": {"label": "ইলেকট্রনিক্স (Electronics)", "engine": "electronics", "default_topic": "ওহমের সূত্র ও বৈদ্যুতিক বর্তনী"},
    "music": {"label": "সংগীত (Music)", "engine": "music", "default_topic": "স্বর, তাল ও ছন্দ"},
}


def supported_subjects():
    return tuple(SUBJECTS.keys())
