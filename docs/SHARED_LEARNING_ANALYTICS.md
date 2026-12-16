# Shared Learning Analytics Adapter

MindLoom provides two optional, shared learning-science capabilities in `src/engines/learning_analytics.py`. They are cross-subject services, not subject engines. Callers supply opaque skill identifiers; no chapter, topic, syllabus, example curriculum or fabricated learner history is bundled.

## 1. Cohort knowledge estimation (pyBKT)

- Requires explicit `consent_confirmed=True`.
- Accepts pseudonymous learner IDs, opaque skill IDs, ordered attempts and binary correctness values.
- Validates event shape, duplicate sequence numbers, response values, event limits and minimum cohort/sequence coverage.
- Maps arbitrary skill IDs to safe internal tokens before calling pyBKT.
- Fits a cohort model and returns the latest state/mastery and predicted response probabilities for each learner-skill pair.
- Requires at least two learners per skill and at least two responses per learner-skill pair.

## 2. Online response-shift monitoring (River ADWIN)

Create one `OnlineResponseDriftMonitor` instance per pseudonymous learner and opaque skill stream. Each `update(correct, consent_confirmed=True)` consumes one boolean response outcome, maintains an in-memory observed accuracy/error rate, and feeds the error signal to River's ADWIN detector. The detector's `drift_detected` signal indicates a statistical change in the response-error distribution; it does not identify the cause or prove forgetting.

The default ADWIN grace period is 30 observations. `detector_ready` remains false before that threshold. Detection may take longer and depends on the configured delta/clock and actual stream. Do not interpret a no-drift signal as proof of mastery or stable learning.

## Installation and execution boundary

Install `requirements-optional/learning-science.txt` in a dedicated worker. Both pyBKT and River are imported lazily. Missing optional dependencies produce `LearningAnalyticsUnavailable`; no fake score or silent fallback is generated. Do not run fitting or monitoring in the public Vercel/FastAPI request process. Use worker CPU/memory/time limits and define explicit state lifecycle/retention.

## Privacy and limitations

- The caller must establish consent, learner ownership, authorization, retention/deletion policy and pseudonymization before invoking either capability.
- The adapter does not read from Supabase, expose a public API route, persist learner events, or automatically alter a student's learning path.
- The online monitor keeps state only in the Python object; restarting or discarding it resets the detector. The caller owns lifecycle and any permitted storage.
- Mastery probability is a model estimate, not a diagnosis, grade or guarantee. A drift alert is not proof of forgetting, low ability, misconduct or a specific cause.
- Validate calibration and subgroup performance on representative, consented data before consequential use. Review context and gather additional evidence before changing instruction.

## Verification

`tests/test_learning_analytics.py` tests consent, schema validation, cohort guards, optional dependency failures, safe skill tokenization, latest-state selection, online accuracy updates, drift-signal propagation and invalid updates using test doubles. These tests validate adapter contracts; they do not claim that pyBKT/River are installed in production or trained on MindLoom student data.
