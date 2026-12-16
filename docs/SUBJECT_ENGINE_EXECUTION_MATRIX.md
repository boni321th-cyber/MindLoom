# Subject-engine execution matrix

## Scope

This matrix tests real calls through `GlobalCore.route`, not just module
imports or subject registration. The test inputs are temporary fixtures and
are not stored as curriculum, source passages, or learner records.

## Implemented capability execution

The automated matrix exercises deterministic handlers in 14 subject engines:

- Astronomy: Kepler orbital period.
- Bangla and English: text profiling.
- Biology: DNA sequence analysis.
- Chemistry: reaction balancing.
- Computer Science: non-executing Python static analysis.
- Economics: linear market equilibrium and midpoint elasticity.
- Electronics: Ohm's law.
- Geography: great-circle distance and spherical polygon area.
- ICT: number-base conversion and Boolean truth tables.
- Mathematics: bounded polynomial equation solving.
- Music: MIDI pitch/frequency conversion.
- Physics: projectile motion, linear kinematics, work and energy.
- Statistics: descriptive statistics, frequency tables, Pearson correlation,
  probability distributions and hypothesis testing.

The matrix currently executes 24 capability calls. A passing test means the
handler produced a valid result for that test fixture; it does not prove
complete subject expertise, comprehensive domain coverage, or pedagogical
quality.

## Explicitly unimplemented capability behaviour

Eleven subject engines currently provide the shared source-grounded lifecycle
but no dedicated domain-specific computational handler:
Accounting & Finance, Arts & Design, Business & Management, Engineering,
Health & Sports Science, History, Law, Philosophy & Ethics, Political Science,
Psychology, and Sociology & Anthropology.

For these subjects, an unknown domain capability must return
`build_required` with `approval_required`; it must not fabricate a result or
pretend that a capability exists. Source retrieval without approved passages
also returns no evidence.

## How to run

```powershell
python -m unittest tests.test_subject_engine_capability_matrix -v
```

Optional scientific libraries remain optional and are loaded lazily by the
relevant capability. The matrix uses the deterministic reaction-balancing path
and SciPy-backed Statistics operations, which CI must provision through its
optional science dependencies.

## What this does not establish

- It does not test every input boundary for every handler; each capability
  still needs dedicated unit, property-based and reference-value tests.
- It does not measure factual accuracy of generated explanations.
- It does not execute subject-engine handlers as part of the shared AI lesson
  generator.
- It does not establish production performance or learner learning gain.


## Edge-case hardening (2026-12-16)

A focused regression audit found three correctness gaps in implemented tools:

- Biology DNA analysis previously converted arbitrary input objects to strings.
  It now accepts text only, preventing lists/numbers/dictionaries from silently
  becoming pseudo-sequences. RNA U-to-T normalization and ambiguous N handling
  remain explicit.
- Music MIDI conversion previously truncated fractional note values via
  `int()` (for example, 69.5 could be reported as MIDI note 69). It now
  requires an exactly integer-valued finite note before range checking.
- Electronics Ohm's-law solving previously allowed zero or negative resistance
  to be derived from voltage/current pairs. The derived resistance must now be
  strictly positive, consistent with the declared passive-resistor model.

Regression tests cover malformed types, fractional and non-finite MIDI values,
RNA normalization, ambiguous bases and positive/invalid derived resistance.


## Strict input-contract regression batch (2026-12-16)

A further audit found that the Mathematics wrapper and the symbolic solver
silently converted non-text equations into strings. The ICT Boolean-expression
handler did the same for arbitrary objects. These conversions can obscure
caller bugs and create misleading error behavior. Both layers of the
Mathematics path now require an actual string, and the ICT expression parser
also requires text before tokenization. Valid equation solving and truth-table
evaluation remain covered by positive regression cases.

Tests: `tests/test_engine_input_contracts.py`. These checks use ephemeral
invalid values only and add no stored examples, topics or curriculum.


## Cross-engine contract and source-ingestion hardening (2026-12-16)

A shared-base audit found that passage ingestion and PDF-page ingestion were
silently stringifying arbitrary caller values. This could turn structured
objects or invalid page metadata into plausible-looking source records.
All 25 subject engines inherit the affected source-grounded lifecycle, so the
fix is shared rather than duplicated in each wrapper.

Changes:
- Source passage IDs, text, title, locator and optional provenance fields now
  require actual text values and have explicit size bounds.
- A single ingestion batch is capped at 1,000 passages; each passage text is
  capped at 200,000 characters.
- PDF ingestion rejects non-text titles, hashes, subjects and page content;
  boolean page numbers are rejected even though Python treats bool as int.
- Original filename provenance is now preserved in stored passage metadata.
- Capability declarations validate typed specs, normalized text IDs,
  descriptions, required-field tuples, duplicate fields and versions.
- Capability execution/planning rejects non-text capability IDs rather than
  stringifying arbitrary values. Registration remains lazy and unsupported
  capabilities still require an approved build proposal.

Tests cover all 25 engines' shared query contract and manifest, malformed source
records, PDF page boundaries, and strict capability metadata. Test passages
are ephemeral and never become seeded curriculum or learner data.
