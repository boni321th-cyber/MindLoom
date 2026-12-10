from src.engines.registry import supported_subjects, SUBJECTS


def test_required_subjects_are_registered():
    subjects = set(supported_subjects())
    assert {"math", "physics", "chemistry", "biology", "statistics", "geography"} <= subjects


def test_subject_metadata_is_complete():
    assert all(item.get("label") and item.get("engine") for item in SUBJECTS.values())
