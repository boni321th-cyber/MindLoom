"""Coverage integrity checks for the ephemeral 25-subject topic benchmark."""
import unittest

from src.engines.global_core import GlobalCore
from tests.subject_topic_benchmark import ADDITIONAL_SUBJECT_CASES, TOPIC_CASES


class SubjectTopicQualityTests(unittest.TestCase):
    def test_at_least_six_distinct_topics_for_every_registered_engine(self):
        cases = {**TOPIC_CASES, **ADDITIONAL_SUBJECT_CASES}
        self.assertEqual(set(cases), set(GlobalCore().subjects))
        self.assertEqual(len(cases), 25)
        for subject, prompts in cases.items():
            with self.subTest(subject=subject):
                self.assertGreaterEqual(len(prompts), 6)
                self.assertEqual(len(prompts), len(set(prompts)))
                self.assertTrue(all(isinstance(p, str) and len(p.strip()) >= 30
                                    for p in prompts))

    def test_topic_fixture_has_no_persisted_curriculum_side_effect(self):
        # The benchmark is a pure prompt fixture; it has no ingestion/storage calls.
        import inspect
        from tests import subject_topic_benchmark
        source = inspect.getsource(subject_topic_benchmark.main)
        self.assertIn("generate_lesson", source)
        self.assertIn("test_inputs_persisted_as_knowledge", source)
        self.assertNotIn("ingest_document(", source)


if __name__ == "__main__":
    unittest.main()
