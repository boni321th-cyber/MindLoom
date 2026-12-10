"""Basic Bangla and English grammar lesson engine."""
def _step(say, lines):
    return {"say": say, "text": "\n".join(lines), "note": ""}


def language_lesson(subject, topic, level="beginner"):
    text = (topic or "").lower()
    if subject == "english" and any(term in text for term in ("parts of speech", "বাক্যের পদ", "noun", "pronoun")):
        title = "Parts of Speech"
        parts = [
            ("Noun", "A noun names a person, place, thing, or idea. Example: student, Dhaka, book."),
            ("Pronoun", "A pronoun is used instead of a noun. Example: he, she, they, it."),
            ("Verb", "A verb expresses an action or state. Example: read, write, is."),
            ("Adjective", "An adjective describes a noun or pronoun. Example: bright, careful, blue."),
            ("Adverb", "An adverb modifies a verb, adjective, or another adverb. Example: slowly, very."),
        ]
    elif subject == "bangla" and any(term in text for term in ("ব্যাকরণ", "পদ", "বিশেষ্য", "সর্বনাম", "ক্রিয়া", "ক্রিয়া")):
        title = "বাংলা ব্যাকরণ: পদ পরিচয়"
        parts = [
            ("বিশেষ্য", "যে পদে ব্যক্তি, বস্তু, স্থান, গুণ বা ভাবের নাম বোঝায়। উদাহরণ: বই, ঢাকা, সততা।"),
            ("সর্বনাম", "বিশেষ্য পদের পরিবর্তে ব্যবহৃত পদ। উদাহরণ: আমি, তুমি, তারা।"),
            ("বিশেষণ", "যে পদ বিশেষ্য বা সর্বনামের দোষ, গুণ, অবস্থা বা সংখ্যা বোঝায়। উদাহরণ: সুন্দর, পাঁচটি।"),
            ("ক্রিয়া", "যে পদ দিয়ে কাজ করা, হওয়া বা থাকা বোঝায়। উদাহরণ: পড়ে, যায়, আছে।"),
            ("অব্যয়", "যে পদের রূপের পরিবর্তন হয় না। উদাহরণ: এবং, কিন্তু, যদি।"),
        ]
    else:
        return None
    steps = [_step("আজকের ব্যাকরণ পাঠ: " + title, [title])]
    for heading, detail in parts:
        steps.append(_step(heading + " কী?", [heading, detail]))
    steps.append(_step("নিজে উদাহরণ তৈরি করে অনুশীলন করো।", [heading + ": " + detail for heading, detail in parts]))
    return {"title": title, "steps": steps, "_model": "LanguageEngine", "_level": level}
