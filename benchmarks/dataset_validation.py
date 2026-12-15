"""Strict structural validation for the live complex-topic benchmark dataset."""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

EXPECTED_COUNT = 100
EXPECTED_DISTRIBUTION = {"mathematics": 34, "physics": 33, "chemistry": 33}


def _normalise_prompt(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def validate_dataset(cases: Any) -> dict[str, Any]:
    if not isinstance(cases, list):
        raise ValueError("Benchmark dataset must be a JSON array.")
    if len(cases) != EXPECTED_COUNT:
        raise ValueError(f"Expected exactly {EXPECTED_COUNT} benchmark cases; found {len(cases)}.")

    prompts: dict[str, int] = {}
    distribution: Counter[str] = Counter()
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise ValueError(f"Case {index} must be an object.")
        prompt = case.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"Case {index} has an empty or invalid prompt.")
        normalised = _normalise_prompt(prompt)
        if normalised in prompts:
            raise ValueError(f"Duplicate prompts at cases {prompts[normalised]} and {index}.")
        prompts[normalised] = index

        subject = case.get("subject")
        if subject not in EXPECTED_DISTRIBUTION:
            raise ValueError(f"Case {index} uses unsupported benchmark subject: {subject!r}.")
        distribution[subject] += 1

        required = case.get("required")
        if not isinstance(required, list) or not required:
            raise ValueError(f"Case {index} must define at least one required concept.")
        if any(not isinstance(term, str) or not term.strip() for term in required):
            raise ValueError(f"Case {index} contains an invalid required concept.")
        if len({_normalise_prompt(term) for term in required}) != len(required):
            raise ValueError(f"Case {index} repeats a required concept.")
        if not isinstance(case.get("intent"), str) or not case["intent"].strip():
            raise ValueError(f"Case {index} has no valid intent.")

    actual = dict(distribution)
    if actual != EXPECTED_DISTRIBUTION:
        raise ValueError(f"Benchmark subject distribution mismatch: expected {EXPECTED_DISTRIBUTION}, found {actual}.")
    return {"case_count": len(cases), "subject_distribution": actual, "duplicate_prompts": 0}
