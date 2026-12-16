import sys
import types
import unittest
from unittest.mock import patch

from src.engines.learning_analytics import (
    LearningAnalyticsInputError,
    LearningAnalyticsUnavailable,
    estimate_cohort_mastery,
)


def cohort_events():
    return [
        {"learner_id": "pseudonym-a", "skill_id": "opaque-skill-x", "sequence": 1, "correct": 0},
        {"learner_id": "pseudonym-a", "skill_id": "opaque-skill-x", "sequence": 2, "correct": 1},
        {"learner_id": "pseudonym-b", "skill_id": "opaque-skill-x", "sequence": 1, "correct": 1},
        {"learner_id": "pseudonym-b", "skill_id": "opaque-skill-x", "sequence": 2, "correct": 1},
    ]


class FakeFrame:
    def __init__(self, rows):
        self.rows = rows

    def to_dict(self, orient):
        assert orient == "records"
        return [
            {
                "user_id": row["learner_id"],
                "skill_name": row["skill_token"],
                "order_id": row["event_order"],
                "correct_predictions": 0.75,
                "state_predictions": 0.8 if row["is_correct"] else 0.4,
            }
            for row in self.rows
        ]


class FakeModel:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.fitted = None

    def fit(self, *, data, defaults):
        self.fitted = (data, defaults)

    def predict(self, *, data):
        return data


class LearningAnalyticsTests(unittest.TestCase):
    def _install_fake_dependencies(self):
        pandas = types.ModuleType("pandas")
        pandas.DataFrame = FakeFrame
        pybkt = types.ModuleType("pyBKT")
        models = types.ModuleType("pyBKT.models")
        models.Model = FakeModel
        pybkt.models = models
        return patch.dict(sys.modules, {
            "pandas": pandas, "pyBKT": pybkt, "pyBKT.models": models
        })

    def test_requires_explicit_consent(self):
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(cohort_events(), consent_confirmed=False)

    def test_rejects_single_learner_or_short_sequence(self):
        events = cohort_events()[:2]
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(events, consent_confirmed=True)

    def test_rejects_duplicate_sequence_and_invalid_correctness(self):
        events = cohort_events()
        events[1]["sequence"] = 1
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(events, consent_confirmed=True)
        events = cohort_events()
        events[0]["correct"] = 2
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(events, consent_confirmed=True)

    def test_estimates_latest_mastery_without_bundled_curriculum(self):
        with self._install_fake_dependencies():
            result = estimate_cohort_mastery(cohort_events(), consent_confirmed=True)
        self.assertEqual(result["status"], "estimated")
        self.assertEqual(result["model"], "pyBKT")
        self.assertEqual(result["cohort_learners"], 2)
        self.assertEqual(result["skills_observed"], 1)
        self.assertEqual(len(result["estimates"]), 2)
        self.assertEqual(result["estimates"][0]["sequence"], 2)
        self.assertEqual(result["estimates"][0]["observed_attempts"], 2)
        self.assertIn("not a diagnosis", result["limitations"])

    def test_optional_dependency_failure_is_explicit(self):
        with patch.dict(sys.modules, {"pandas": None, "pyBKT": None, "pyBKT.models": None}):
            with self.assertRaises(LearningAnalyticsUnavailable):
                estimate_cohort_mastery(cohort_events(), consent_confirmed=True)

    def test_record_limit_is_enforced(self):
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(cohort_events(), consent_confirmed=True, max_records=2)


if __name__ == "__main__":
    unittest.main()
