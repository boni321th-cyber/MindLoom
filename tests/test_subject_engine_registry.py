import unittest

from src.engines.subject_engine_registry import (
    SubjectEngine, SubjectEngineRegistry, TopicCapability,
)


def _ok(data):
    return {"ok": True, "answer": data["value"] * 2}


class SubjectEngineRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = SubjectEngineRegistry()

    def _biology(self, capabilities=None):
        return SubjectEngine(
            subject_id="biology",
            display_name="Biology",
            version="1.0",
            description="Chapter-based Biology expert engine",
            chapters=("cell_biology", "genetics"),
            topics_by_chapter={
                "cell_biology": ("cell_structure", "membrane_transport"),
                "genetics": ("monohybrid_cross",),
            },
            topic_capabilities=capabilities or {},
        )

    def test_topic_cannot_run_without_parent_subject_engine(self):
        result = self.registry.execute_topic(
            "biology", "genetics", "monohybrid_cross", {"value": 2}
        )
        self.assertEqual(result["status"], "subject_engine_unavailable")

    def test_declared_subject_topic_executes(self):
        self.registry.register_subject(self._biology({
            "monohybrid_cross": TopicCapability(
                "Punnett cross", "Bounded genetics calculator", _ok, ("value",)
            )
        }))
        result = self.registry.execute_topic(
            "biology", "genetics", "monohybrid_cross", {"value": 4}
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["answer"], 8)
        self.assertEqual(result["engine_version"], "1.0")

    def test_declared_but_not_yet_implemented_topic_is_not_executable(self):
        self.registry.register_subject(self._biology())
        result = self.registry.execute_topic(
            "biology", "cell_biology", "cell_structure", {}
        )
        self.assertEqual(result["status"], "topic_capability_unavailable")

    def test_topic_cannot_be_attached_to_wrong_chapter(self):
        self.registry.register_subject(self._biology({
            "monohybrid_cross": TopicCapability("Cross", "Genetics", _ok)
        }))
        result = self.registry.execute_topic(
            "biology", "cell_biology", "monohybrid_cross", {"value": 1}
        )
        self.assertEqual(result["status"], "topic_not_in_chapter")

    def test_topic_capability_must_belong_to_declared_syllabus(self):
        with self.assertRaises(ValueError):
            self.registry.register_subject(self._biology({
                "photosynthesis": TopicCapability("Photosynthesis", "Not declared", _ok)
            }))

    def test_required_fields_are_enforced(self):
        self.registry.register_subject(self._biology({
            "monohybrid_cross": TopicCapability("Cross", "Genetics", _ok, ("value",))
        }))
        result = self.registry.execute_topic(
            "biology", "genetics", "monohybrid_cross", {}
        )
        self.assertEqual(result["status"], "invalid_input")
        self.assertEqual(result["missing_fields"], ["value"])

    def test_duplicate_subject_engines_are_rejected(self):
        self.registry.register_subject(self._biology())
        with self.assertRaises(ValueError):
            self.registry.register_subject(self._biology())

    def test_subject_manifest_reports_implemented_coverage_separately(self):
        self.registry.register_subject(self._biology({
            "monohybrid_cross": TopicCapability("Cross", "Genetics", _ok)
        }))
        manifest = self.registry.list_subjects()[0]
        self.assertEqual(manifest["topic_count"], 3)
        self.assertEqual(manifest["executable_topic_count"], 1)


if __name__ == "__main__":
    unittest.main()
