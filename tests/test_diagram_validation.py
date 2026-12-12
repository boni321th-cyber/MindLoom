import copy
import unittest

from src.engines.diagram_lesson import validate


def valid_spec():
    return {
        "title": "জলচক্র",
        "intro": "আজ আমরা জলচক্রের ধাপগুলো শিখব।",
        "overview": "পানি বাষ্প হয়ে মেঘে যায় এবং বৃষ্টি হয়ে ফিরে আসে।",
        "nodes": [
            {"id": "sea", "label": "সমুদ্র", "icon": "sea"},
            {"id": "vap", "label": "জলীয় বাষ্প", "icon": "vapor"},
            {"id": "cloud", "label": "মেঘ", "icon": "cloud"},
        ],
        "edges": [
            {"from": "sea", "to": "vap", "label": "বাষ্পীভবন", "step": 1},
            {"from": "vap", "to": "cloud", "label": "ঘনীভবন", "step": 2},
        ],
        "steps": [
            {"step": 1, "say": "সূর্যের তাপে সমুদ্রের পানি বাষ্প হয়।"},
            {"step": 2, "say": "জলীয় বাষ্প ঠান্ডা হয়ে মেঘ তৈরি করে।"},
        ],
        "summary": {"say": "এইভাবে জলচক্র চলতে থাকে।", "lines": ["পানি বাষ্প হয়", "মেঘ থেকে বৃষ্টি হয়"]},
    }


class DiagramValidationTests(unittest.TestCase):
    def test_valid_spec_is_normalized(self):
        result = validate(valid_spec())
        self.assertEqual(result["layout"], "free")
        self.assertEqual(len(result["nodes"]), 3)
        self.assertEqual([s["step"] for s in result["steps"]], [1, 2])

    def test_duplicate_and_missing_narration_are_rejected(self):
        spec = valid_spec()
        spec["steps"].append(copy.deepcopy(spec["steps"][0]))
        with self.assertRaises(ValueError):
            validate(spec)
        spec = valid_spec()
        spec["steps"].pop()
        with self.assertRaises(ValueError):
            validate(spec)

    def test_non_integer_edge_step_is_rejected(self):
        spec = valid_spec()
        spec["edges"][0]["step"] = 1.5
        with self.assertRaises(ValueError):
            validate(spec)

    def test_summary_requires_two_to_four_lines(self):
        spec = valid_spec()
        spec["summary"]["lines"] = ["একটি লাইন"]
        with self.assertRaises(ValueError):
            validate(spec)

    def test_unknown_nodes_and_invalid_narration_are_rejected(self):
        spec = valid_spec()
        spec["edges"][0]["to"] = "missing"
        with self.assertRaises(ValueError):
            validate(spec)
        spec = valid_spec()
        spec["steps"][0]["say"] = "short"
        with self.assertRaises(ValueError):
            validate(spec)


if __name__ == "__main__":
    unittest.main()
