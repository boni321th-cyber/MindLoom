import sys
import types
import unittest
from unittest.mock import patch

from src.engines.learning_analytics import (
    LearningAnalyticsInputError,
    LearningAnalyticsUnavailable,
    OnlineResponseDriftMonitor,
    estimate_cohort_mastery,
    evaluate_prediction_calibration,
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
        return [{
            "user_id": row["learner_id"],
            "skill_name": row["skill_token"],
            "order_id": row["event_order"],
            "correct_predictions": 0.75,
            "state_predictions": 0.8 if row["is_correct"] else 0.4,
        } for row in self.rows]


class FakeModel:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def fit(self, *, data, defaults):
        self.defaults = defaults

    def predict(self, *, data):
        return data


class FakeADWIN:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.drift_detected = False
        self.values = []

    def update(self, value):
        self.values.append(value)
        self.drift_detected = len(self.values) == 3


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

    def _install_fake_river(self):
        river = types.ModuleType("river")
        drift = types.ModuleType("river.drift")
        drift.ADWIN = FakeADWIN
        river.drift = drift
        return patch.dict(sys.modules, {"river": river, "river.drift": drift})

    def test_requires_explicit_consent_for_cohort_fit(self):
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(cohort_events(), consent_confirmed=False)

    def test_rejects_single_learner_or_short_sequence(self):
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(cohort_events()[:2], consent_confirmed=True)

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

    def test_missing_pybkt_is_explicit(self):
        with patch.dict(sys.modules, {"pandas": None, "pyBKT": None, "pyBKT.models": None}):
            with self.assertRaises(LearningAnalyticsUnavailable):
                estimate_cohort_mastery(cohort_events(), consent_confirmed=True)

    def test_record_limit_is_enforced(self):
        with self.assertRaises(LearningAnalyticsInputError):
            estimate_cohort_mastery(cohort_events(), consent_confirmed=True, max_records=2)

    def test_online_monitor_requires_consent_and_valid_identity(self):
        with self.assertRaises(LearningAnalyticsInputError):
            OnlineResponseDriftMonitor(
                learner_id="pseudonym", skill_id="skill",
                consent_confirmed=False,
            )
        with self.assertRaises(LearningAnalyticsInputError):
            OnlineResponseDriftMonitor(
                learner_id="", skill_id="skill", consent_confirmed=True,
            )

    def test_online_monitor_tracks_accuracy_and_drift_signal(self):
        with self._install_fake_river():
            monitor = OnlineResponseDriftMonitor(
                learner_id="pseudonym", skill_id="opaque-skill",
                consent_confirmed=True, grace_period=10,
            )
            first = monitor.update(True, consent_confirmed=True)
            second = monitor.update(False, consent_confirmed=True)
            third = monitor.update(True, consent_confirmed=True)
        self.assertEqual(first["observations"], 1)
        self.assertEqual(second["observed_accuracy"], 0.5)
        self.assertTrue(third["drift_detected"])
        self.assertEqual(third["status"], "drift_detected")
        self.assertFalse(third["detector_ready"])
        self.assertEqual(third["signal_scope"], "response_error_distribution")

    def test_online_monitor_rejects_non_boolean_and_missing_consent(self):
        with self._install_fake_river():
            monitor = OnlineResponseDriftMonitor(
                learner_id="pseudonym", skill_id="opaque-skill",
                consent_confirmed=True,
            )
            with self.assertRaises(LearningAnalyticsInputError):
                monitor.update(1, consent_confirmed=True)
            with self.assertRaises(LearningAnalyticsInputError):
                monitor.update(True, consent_confirmed=False)

    def test_river_dependency_failure_is_explicit(self):
        with patch.dict(sys.modules, {"river": None, "river.drift": None}):
            with self.assertRaises(LearningAnalyticsUnavailable):
                OnlineResponseDriftMonitor(
                    learner_id="pseudonym", skill_id="opaque-skill",
                    consent_confirmed=True,
                )


if __name__ == "__main__":
    unittest.main()


    def test_calibration_metrics_for_perfect_predictions(self):
        records = [
            {"predicted_probability": 0.0, "actual": False},
            {"predicted_probability": 1.0, "actual": True},
            {"predicted_probability": 0.1, "actual": False},
            {"predicted_probability": 0.9, "actual": True},
        ]
        result = evaluate_prediction_calibration(
            records, consent_confirmed=True, out_of_sample_confirmed=True, bins=10
        )
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(result["observations"], 4)
        self.assertAlmostEqual(result["brier_score"], 0.005)
        self.assertGreater(result["log_loss"], 0)
        self.assertGreaterEqual(result["expected_calibration_error"], 0)
        self.assertEqual(len(result["reliability_bins"]), 10)

    def test_calibration_requires_consent_and_held_out_predictions(self):
        records = [{"predicted_probability": 0.7, "actual": True}]
        with self.assertRaises(LearningAnalyticsInputError):
            evaluate_prediction_calibration(
                records, consent_confirmed=False, out_of_sample_confirmed=True
            )
        with self.assertRaises(LearningAnalyticsInputError):
            evaluate_prediction_calibration(
                records, consent_confirmed=True, out_of_sample_confirmed=False
            )

    def test_calibration_rejects_nan_infinity_and_out_of_range(self):
        for probability in (float("nan"), float("inf"), -0.1, 1.1, True):
            with self.subTest(probability=probability):
                with self.assertRaises(LearningAnalyticsInputError):
                    evaluate_prediction_calibration(
                        [{"predicted_probability": probability, "actual": 1}],
                        consent_confirmed=True, out_of_sample_confirmed=True,
                    )

    def test_calibration_rejects_invalid_outcome_and_empty_input(self):
        for records in (
            [{"predicted_probability": 0.5, "actual": 2}],
            [],
        ):
            with self.subTest(records=records):
                with self.assertRaises(LearningAnalyticsInputError):
                    evaluate_prediction_calibration(
                        records, consent_confirmed=True, out_of_sample_confirmed=True
                    )

    def test_calibration_enforces_bin_and_record_limits(self):
        record = [{"predicted_probability": 0.5, "actual": 1}]
        with self.assertRaises(LearningAnalyticsInputError):
            evaluate_prediction_calibration(
                record, consent_confirmed=True, out_of_sample_confirmed=True, bins=1
            )
        with self.assertRaises(LearningAnalyticsInputError):
            evaluate_prediction_calibration(
                record, consent_confirmed=True, out_of_sample_confirmed=True, max_records=0
            )
