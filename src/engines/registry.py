"""Subject engine capability registry. Engines are loaded lazily by the orchestrator."""

SUBJECTS = {
    "math": {"label": "গণিত (Math)", "engine": "mathematics"},
    "physics": {"label": "পদার্থবিজ্ঞান (Physics)", "engine": "physics"},
    "chemistry": {"label": "রসায়ন (Chemistry)", "engine": "chemistry"},
    "biology": {"label": "জীববিজ্ঞান (Biology)", "engine": "biology"},
    "statistics": {"label": "পরিসংখ্যান (Statistics)", "engine": "statistics"},
    "geography": {"label": "ভূগোল ও পরিবেশ (Geography)", "engine": "geography"},
    "history": {"label": "ইতিহাস (History)", "engine": "history"},
    "economics": {"label": "অর্থনীতি (Economics)", "engine": "economics"},
    "computer": {"label": "কম্পিউটার ও ICT", "engine": "ict"},
    "english": {"label": "ইংরেজি (English)", "engine": "language"},
    "bangla": {"label": "বাংলা (Bangla)", "engine": "language"},
    "science": {"label": "সাধারণ বিজ্ঞান (Science)", "engine": "concepts"},
}


def supported_subjects():
    return tuple(SUBJECTS.keys())
