"""Consent-gated, cohort-trained Bayesian Knowledge Tracing adapter.

This is a shared learning-science capability, not a subject engine. It accepts
only caller-supplied learner events and never reads or persists student data.
Run it in an isolated learning-analytics worker, not the public API process.
"""
from __future__ import annotations

import math
from collections import Counter
from typing import Any, Iterable


class LearningAnalyticsInputError(ValueError):
    """Raised when learner events are incomplete or unsafe to model."""


class LearningAnalyticsUnavailable(RuntimeError):
    """Raised when the optional pyBKT worker dependencies are unavailable."""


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
    """Fit pyBKT on a consented cohort and return each learner-skill's latest state.

    learner_id must be pseudonymous. skill_id is an opaque, caller-defined
    identifier; no curriculum, topic names, or example records are bundled.
    """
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

    frame_rows = [{
        "learner_id": event["learner_id"],
        "event_order": event["sequence"],
        "skill_token": skill_tokens[event["skill_id"]],
        "is_correct": event["correct"],
    } for event in events]
    frame = pd.DataFrame(frame_rows)
    defaults = {
        "user_id": "learner_id",
        "order_id": "event_order",
        "skill_name": "skill_token",
        "correct": "is_correct",
    }

    try:
        model = Model(seed=seed, num_fits=1, parallel=False)
        model.fit(data=frame, defaults=defaults)
        predictions = model.predict(data=frame)
        prediction_rows = predictions.to_dict(orient="records")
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
