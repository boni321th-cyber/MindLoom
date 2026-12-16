# Shared Learning Analytics Adapter

MindLoom now has a concrete, optional pyBKT adapter at `src/engines/learning_analytics.py`. It is a **shared cross-subject capability**, not a new subject engine. Callers provide opaque skill identifiers; no chapter, topic, syllabus, example curriculum or fabricated learner history is bundled.

## What it does

- Requires explicit `consent_confirmed=True` at the service boundary.
- Accepts pseudonymous learner IDs, opaque skill IDs, ordered attempts and binary correctness values.
- Validates event shape, duplicate sequence numbers, response values, event limits and minimum cohort/sequence coverage before fitting.
- Maps arbitrary skill IDs to safe internal tokens before calling pyBKT. This avoids passing learner-defined names through pyBKT's skill-name matching.
- Fits one cohort model and returns the latest state/mastery and predicted response probabilities for each learner-skill pair.
- Does not persist events, log learner payloads, fetch remote data or train from synthetic examples.

## Data contract

Each event is supplied by the caller:

```python
{
    "learner_id": "pseudonymous-id",
    "skill_id": "opaque-skill-id",
    "sequence": 1,
    "correct": True
}
```

For each skill, the cohort must contain at least two learners; each learner must have at least two observed responses for that skill. Sequence numbers must be unique per learner. A request is limited to 5,000 events by default (and at most 50,000 if explicitly configured by the trusted worker).

## Use

Install `requirements-optional/learning-science.txt` in a dedicated worker, then call `estimate_cohort_mastery(records, consent_confirmed=True)`. The adapter imports pandas and pyBKT lazily. Missing optional dependencies produce an explicit `LearningAnalyticsUnavailable` error; no silent fallback or invented mastery score is returned.

## Safety and production boundary

- Do not call this from the public Vercel/FastAPI request process.
- Run cohort fitting in an isolated worker with resource/time limits.
- The caller must establish consent, learner ownership, authorization, retention/deletion policy and pseudonymization before invoking the adapter.
- This adapter does not currently read from Supabase, expose a public API route, store fitted models, or automatically alter a student's learning path.
- Mastery probability is a model estimate, not a diagnosis, grade, or guarantee. Calibrate on representative, consented data and evaluate subgroup performance before using it for consequential recommendations.
- pyBKT fitting performance varies by platform; its upstream project documents a substantially slower pure-Python fallback on platforms without a compiled extension. Benchmark the actual worker image before setting concurrency.

## Verification

`tests/test_learning_analytics.py` covers consent, schema validation, cohort-size and sequence guards, dependency failure, safe skill tokenization, latest-state selection and output shape using isolated test doubles. These tests do not claim that pyBKT is installed or that a real model has been trained on MindLoom student data.
