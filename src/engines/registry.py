"""Subject engine capability registry. Optional engines are loaded by the orchestrator on demand."""

SUBJECTS = {
    "math": {"label": "গণিত (Math)", "engine": "math"},
    "physics": {"label": "পদার্থবিজ্ঞান (Physics)", "engine": "physics"},
    "chemistry": {"label": "রসায়ন (Chemistry)", "engine": "chemistry"},
    "biology": {"label": "জীববিজ্ঞান (Biology)", "engine": "biology"},
    "science": {"label": "সাধারণ বিজ্ঞান (Science)", "engine": "science"},
    "statistics": {"label": "পরিসংখ্যান (Statistics)", "engine": "ai"},
    "geography": {"label": "ভূগোল ও পরিবেশ (Geography)", "engine": "ai"},
    "english": {"label": "ইংরেজি (English)", "engine": "ai"},
    "bangla": {"label": "বাংলা (Bangla)", "engine": "ai"},
    "economics": {"label": "অর্থনীতি (Economics)", "engine": "ai"},
    "computer": {"label": "কম্পিউটার ও ICT", "engine": "ai"},
}


def supported_subjects():
    return tuple(SUBJECTS.keys())
