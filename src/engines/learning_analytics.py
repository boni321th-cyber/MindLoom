"""Shared, consent-gated learning-science capabilities.

Cohort knowledge estimation uses pyBKT; online response-shift monitoring uses
River ADWIN. These adapters accept caller-supplied events only and keep no
persistent learner data. Run them in isolated workers, never in the public API.
"""
from __future__ import annotations

import math
from collections import Counter
from typing import Any, Iterable


class LearningAnalyticsInputError(ValueError):
    """Raised when learner events are incomplete or unsafe to model."""


class LearningAnalyticsUnavailable(RuntimeError):
    """Raised when optional learning-science worker dependencies are unavailable."""


_LIMITATIONS = (
    "Mastery is a model estimate, not a diagnosis, grade, or certainty. "
    "Validate calibration and subgroup performance before using it for decisions."
)


def _validated_events(
    records: Iterable[dict[str, Any]], *, consent_confirmed: bool, max_records: int
) -> list[dict[str, Any]]:
    if consent_confirmed is not True:
        raise LearningAnalyticsInputError("Explicit learner-data consent is required.")
    if isinstance(max_records, bool) or not isinstance(max_records, int) or not 1 <= max_records <= 50000:
        raise LearningAnalyticsInputError("max_records must be between 1 and 50000.")
    if isinstance(records, (str, bytes, dict)):
        raise LearningAnalyticsInputError("records must be an iterable of event objects.")

    events: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    try:
        iterator = iter(records)
    except TypeError as exc:
        raise LearningAnalyticsInputError("records must be iterable.") from exc

    for index, item in enumerate(iterator):
        if index >= max_records:
            raise LearningAnalyticsInputError("Event limit exceeded.")
        if not isinstance(item, dict):
            raise LearningAnalyticsInputError("Every event must be an object.")
        learner = item.get("learner_id")
        skill = item.get("skill_id")
        sequence = item.get("sequence")
        correct = item.get("correct")
        if not isinstance(learner, str) or not learner.strip() or len(learner) > 128:
            raise LearningAnalyticsInputError("learner_id must be a non-empty pseudonymous ID (max 128 chars).")
        if not isinstance(skill, str) or not skill.strip() or len(skill) > 128:
            raise LearningAnalyticsInputError("skill_id must be a non-empty opaque ID (max 128 chars).")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            raise LearningAnalyticsInputError("sequence must be a non-negative integer.")
        if not (isinstance(correct, bool) or (isinstance(correct, int) and correct in (0, 1))):
            raise LearningAnalyticsInputError("correct must be a boolean or integer 0/1.")
        key = (learner.strip(), sequence)
        if key in seen:
            raise LearningAnalyticsInputError("sequence must be unique per learner.")
        seen.add(key)
        events.append({
            "learner_id": learner.strip(),
            "skill_id": skill.strip(),
            "sequence": sequence,
            "correct": int(correct),
        })

    if not events:
        raise LearningAnalyticsInputError("At least one learner event is required.")

    counts: dict[tuple[str, str], int] = Counter(
        (event["learner_id"], event["skill_id"]) for event in events
    )
    learners_by_skill: dict[str, set[str]] = {}
    for learner, skill in counts:
        learners_by_skill.setdefault(skill, set()).add(learner)
    for skill, learners in learners_by_skill.items():
        if len(learners) < 2:
            raise LearningAnalyticsInputError(
                "Each skill needs responses from at least two learners for cohort fitting."
            )
        if any(counts[(learner, skill)] < 2 for learner in learners):
            raise LearningAnalyticsInputError(
                "Each learner-skill sequence needs at least two observed responses."
            )
    return sorted(events, key=lambda event: (
        event["learner_id"], event["skill_id"], event["sequence"]
    ))


def estimate_cohort_mastery(
    records: Iterable[dict[str, Any]],
    *,
    consent_confirmed: bool,
    seed: int = 42,
    max_records: int = 5000,
) -> dict[str, Any]:
    """Fit pyBKT on a consented cohort and return each learner-skill's latest state."""
    events = _validated_events(
        records, consent_confirmed=consent_confirmed, max_records=max_records
    )
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise LearningAnalyticsInputError("seed must be an integer.")

    try:
        import pandas as pd
        from pyBKT.models import Model
    except (ImportError, ModuleNotFoundError) as exc:
        raise LearningAnalyticsUnavailable(
            "Install requirements-optional/learning-science.txt in the isolated worker."
        ) from exc

    skill_ids = sorted({event["skill_id"] for event in events})
    skill_tokens = {skill: f"skill_{index:05d}" for index, skill in enumerate(skill_ids)}
    reverse_skill_tokens = {token: skill for skill, token in skill_tokens.items()}
    frame = pd.DataFrame([{
        "learner_id": event["learner_id"],
        "event_order": event["sequence"],
        "skill_token": skill_tokens[event["skill_id"]],
        "is_correct": event["correct"],
    } for event in events])
    defaults = {
        "user_id": "learner_id",
        "order_id": "event_order",
        "skill_name": "skill_token",
        "correct": "is_correct",
    }

    try:
        model = Model(seed=seed, num_fits=1, parallel=False)
        model.fit(data=frame, defaults=defaults)
        prediction_rows = model.predict(data=frame).to_dict(orient="records")
    except Exception as exc:
        raise LearningAnalyticsUnavailable(
            f"pyBKT cohort fitting or prediction failed ({type(exc).__name__})."
        ) from exc

    if len(prediction_rows) != len(events):
        raise LearningAnalyticsUnavailable("pyBKT returned an unexpected prediction count.")

    latest: dict[tuple[str, str], dict[str, Any]] = {}
    for row in prediction_rows:
        learner = row.get("user_id")
        token = row.get("skill_name")
        sequence = row.get("order_id")
        mastery = row.get("state_predictions")
        predicted_correct = row.get("correct_predictions")
        if token not in reverse_skill_tokens:
            raise LearningAnalyticsUnavailable("pyBKT returned an unknown skill identifier.")
        if not isinstance(learner, str) or isinstance(sequence, bool) or not isinstance(sequence, (int, float)):
            raise LearningAnalyticsUnavailable("pyBKT returned invalid event identifiers.")
        if not isinstance(mastery, (int, float)) or not math.isfinite(mastery) or not 0 <= mastery <= 1:
            raise LearningAnalyticsUnavailable("pyBKT returned an invalid mastery probability.")
        if not isinstance(predicted_correct, (int, float)) or not math.isfinite(predicted_correct) or not 0 <= predicted_correct <= 1:
            raise LearningAnalyticsUnavailable("pyBKT returned an invalid response probability.")
        skill = reverse_skill_tokens[token]
        key = (learner, skill)
        candidate = {
            "learner_id": learner,
            "skill_id": skill,
            "sequence": int(sequence),
            "mastery_probability": float(mastery),
            "predicted_correct_probability": float(predicted_correct),
        }
        if key not in latest or candidate["sequence"] > latest[key]["sequence"]:
            latest[key] = candidate

    expected_pairs = {(event["learner_id"], event["skill_id"]) for event in events}
    if set(latest) != expected_pairs:
        raise LearningAnalyticsUnavailable("pyBKT did not return every learner-skill estimate.")

    estimates = []
    for key, result in sorted(latest.items()):
        attempts = sum(
            1 for event in events
            if (event["learner_id"], event["skill_id"]) == key
        )
        estimates.append({**result, "observed_attempts": attempts})

    return {
        "status": "estimated",
        "model": "pyBKT",
        "cohort_learners": len({event["learner_id"] for event in events}),
        "skills_observed": len(skill_ids),
        "event_count": len(events),
        "estimates": estimates,
        "limitations": _LIMITATIONS,
    }


class OnlineResponseDriftMonitor:
    """Detect shifts in one learner-skill response stream using River ADWIN.

    Create one instance per pseudonymous learner + opaque skill pair. The
    instance is in-memory only; the caller owns lifecycle, access control and
    any permitted persistence. ADWIN detects distribution shifts in errors,
    not the cause of a change or a learner's underlying ability.
    """

    def __init__(
        self,
        *,
        learner_id: str,
        skill_id: str,
        consent_confirmed: bool,
        delta: float = 0.002,
        clock: int = 8,
        grace_period: int = 30,
    ) -> None:
        if consent_confirmed is not True:
            raise LearningAnalyticsInputError("Explicit learner-data consent is required.")
        if not isinstance(learner_id, str) or not learner_id.strip() or len(learner_id) > 128:
            raise LearningAnalyticsInputError("learner_id must be a pseudonymous ID (max 128 chars).")
        if not isinstance(skill_id, str) or not skill_id.strip() or len(skill_id) > 128:
            raise LearningAnalyticsInputError("skill_id must be an opaque ID (max 128 chars).")
        if isinstance(delta, bool) or not isinstance(delta, (int, float)) or not math.isfinite(delta) or not 0 < delta < 1:
            raise LearningAnalyticsInputError("delta must be a finite number between 0 and 1.")
        if isinstance(clock, bool) or not isinstance(clock, int) or clock < 1:
            raise LearningAnalyticsInputError("clock must be a positive integer.")
        if isinstance(grace_period, bool) or not isinstance(grace_period, int) or grace_period < 10:
            raise LearningAnalyticsInputError("grace_period must be an integer of at least 10.")

        try:
            from river import drift
        except (ImportError, ModuleNotFoundError) as exc:
            raise LearningAnalyticsUnavailable(
                "Install requirements-optional/learning-science.txt in the isolated worker."
            ) from exc

        self._learner_id = learner_id.strip()
        self._skill_id = skill_id.strip()
        self._detector = drift.ADWIN(delta=float(delta), clock=clock, grace_period=grace_period)
        self._observations = 0
        self._correct = 0
        self._grace_period = grace_period

    def update(self, correct: bool, *, consent_confirmed: bool) -> dict[str, Any]:
        """Add one response outcome and report observed error-shift signals."""
        if consent_confirmed is not True:
            raise LearningAnalyticsInputError("Explicit learner-data consent is required for every update.")
        if not isinstance(correct, bool):
            raise LearningAnalyticsInputError("correct must be a boolean.")
        self._observations += 1
        self._correct += int(correct)
        self._detector.update(float(not correct))
        drift_detected = bool(self._detector.drift_detected)
        return {
            "status": "drift_detected" if drift_detected else "monitoring",
            "model": "river.ADWIN",
            "observations": self._observations,
            "observed_accuracy": self._correct / self._observations,
            "observed_error_rate": 1.0 - (self._correct / self._observations),
            "drift_detected": drift_detected,
            "detector_ready": self._observations >= self._grace_period,
            "signal_scope": "response_error_distribution",
            "limitations": (
                "A detected shift is a statistical alert, not proof of forgetting, "
                "low ability, misconduct, or a specific cause. Review context and "
                "collect more evidence before changing instruction."
            ),
        }


def evaluate_prediction_calibration(
    records: Iterable[dict[str, Any]],
    *,
    consent_confirmed: bool,
    out_of_sample_confirmed: bool,
    bins: int = 10,
    max_records: int = 50000,
) -> dict[str, Any]:
    """Evaluate probability forecasts against held-out outcomes.

    The caller must guarantee that each probability was generated without
    training on its corresponding outcome. This function cannot establish
    that provenance itself. Equal-width reliability bins are used for ECE.
    """
    if consent_confirmed is not True:
        raise LearningAnalyticsInputError("Explicit learner-data consent is required.")
    if out_of_sample_confirmed is not True:
        raise LearningAnalyticsInputError(
            "Calibration requires caller-confirmed out-of-sample predictions."
        )
    if isinstance(bins, bool) or not isinstance(bins, int) or not 2 <= bins <= 50:
        raise LearningAnalyticsInputError("bins must be an integer between 2 and 50.")
    if isinstance(max_records, bool) or not isinstance(max_records, int) or not 1 <= max_records <= 50000:
        raise LearningAnalyticsInputError("max_records must be between 1 and 50000.")
    if isinstance(records, (str, bytes, dict)):
        raise LearningAnalyticsInputError("records must be an iterable of prediction objects.")

    observations: list[tuple[float, int]] = []
    try:
        iterator = iter(records)
    except TypeError as exc:
        raise LearningAnalyticsInputError("records must be iterable.") from exc

    for index, item in enumerate(iterator):
        if index >= max_records:
            raise LearningAnalyticsInputError("Prediction limit exceeded.")
        if not isinstance(item, dict):
            raise LearningAnalyticsInputError("Every prediction must be an object.")
        probability = item.get("predicted_probability")
        actual = item.get("actual")
        if (
            isinstance(probability, bool)
            or not isinstance(probability, (int, float))
            or not math.isfinite(probability)
            or not 0 <= probability <= 1
        ):
            raise LearningAnalyticsInputError(
                "predicted_probability must be a finite number from 0 to 1."
            )
        if not (
            isinstance(actual, bool)
            or (isinstance(actual, int) and not isinstance(actual, bool) and actual in (0, 1))
        ):
            raise LearningAnalyticsInputError("actual must be a boolean or integer 0/1.")
        observations.append((float(probability), int(actual)))

    if not observations:
        raise LearningAnalyticsInputError("At least one held-out prediction is required.")

    count = len(observations)
    brier = sum((probability - actual) ** 2 for probability, actual in observations) / count
    epsilon = 1e-15
    log_loss = -sum(
        actual * math.log(max(probability, epsilon))
        + (1 - actual) * math.log(max(1 - probability, epsilon))
        for probability, actual in observations
    ) / count

    bucket_rows = [{
        "bin": index,
        "lower_bound": index / bins,
        "upper_bound": (index + 1) / bins,
        "count": 0,
        "mean_predicted_probability": None,
        "observed_positive_rate": None,
    } for index in range(bins)]

    for probability, actual in observations:
        bucket_index = min(int(probability * bins), bins - 1)
        bucket = bucket_rows[bucket_index]
        bucket["count"] += 1
        if bucket["_probability_sum"] if "_probability_sum" in bucket else False:
            pass
        bucket["_probability_sum"] = bucket.get("_probability_sum", 0.0) + probability
        bucket["_actual_sum"] = bucket.get("_actual_sum", 0) + actual

    ece = 0.0
    for bucket in bucket_rows:
        if bucket["count"]:
            mean_probability = bucket.pop("_probability_sum") / bucket["count"]
            observed_rate = bucket.pop("_actual_sum") / bucket["count"]
            bucket["mean_predicted_probability"] = mean_probability
            bucket["observed_positive_rate"] = observed_rate
            ece += (bucket["count"] / count) * abs(mean_probability - observed_rate)
        else:
            bucket.pop("_probability_sum", None)
            bucket.pop("_actual_sum", None)

    return {
        "status": "evaluated",
        "evaluation": "out_of_sample_probability_calibration",
        "observations": count,
        "brier_score": brier,
        "log_loss": log_loss,
        "expected_calibration_error": ece,
        "reliability_bins": bucket_rows,
        "limitations": (
            "Metrics describe this supplied evaluation sample only. They do not "
            "prove generalization, subgroup fairness or causal learning gains. "
            "Use representative held-out data and report sample size and uncertainty."
        ),
    }
