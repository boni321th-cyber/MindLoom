# Subject engine batch status

This batch adds unified subject-facing engines. Chapters, topics, and lessons
remain internal knowledge/teaching structures, not separate engines.

## Implemented in this batch

- Biology: evidence-gated source passage store and approved-passage search.
  No factual textbook content is bundled; verified textbook ingestion remains
  blocked until the source PDF can be reopened and reviewed.
- Chemistry: lazy adapters for RDKit molecule descriptors, ChemPy reaction
  balancing, and Cantera gas equilibrium. Each adapter reports unavailable or
  calculation failure explicitly.
- Physics: ideal projectile motion with explicit no-air-resistance assumption.
- Mathematics: restricted first-degree equation solver.
- ICT: binary/octal/decimal/hexadecimal conversion and Boolean truth tables.
- Statistics: descriptive statistics and ungrouped frequency table.
- Economics: linear demand/supply equilibrium and midpoint price elasticity.
- Geography: NCTB 2026 chapter index only; full textbook ingestion remains
  pending source access and page-by-page verification.
- Global Core: lazy construction and explicit-subject routing across the
  eight registered subject engines.

## Validation status

Regression tests are included in `tests/test_subject_engine_batch.py` and
Geography tests in `tests/test_geography_engine.py`. They have been committed
but not executed by a repository CI runner in this session. Do not report them
as passing until GitHub Actions or local pytest output confirms it.

## Known gaps

- Subject-specific chapter knowledge and lesson generation are not complete.
- Biology and Geography need verified textbook ingestion and citations.
- Chemistry's RDKit Python adapter may remain blocked by Windows Application
  Control; the adapter fails closed and does not substitute invented results.
- Chemistry/Physics/Math engines are new capability surfaces and still need
  deeper acceptance tests, UI lesson-contract integration, and scientific
  cross-validation.
- Statistics needs grouped data, probability and inference; Economics needs
  richer graph-ready schedules and elasticity edge-case validation.
- ICT needs signed arithmetic, fractional conversions and circuit evaluation.
- Global Core currently routes explicit subject IDs; natural-language intent
  classification and app.py integration remain separate work.
