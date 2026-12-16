# Advanced Learning Tooling and Safety

This batch adds five optional worker groups. None is installed into the lightweight
Render API service by default.

## Learning science

- **pyBKT**: Bayesian Knowledge Tracing from ordered student-skill response
  sequences. It estimates latent mastery probabilities; it is not a diagnosis
  and should not be treated as a precise measure from a few answers.
- **River**: incremental machine learning for streams. Use only where online
  updates are justified and monitor drift and model quality.

Use only consented, correctly attributed learner events. Keep data minimization,
retention, deletion and access controls. Validate calibration and subgroup
performance before recommendations affect a learner's experience. Never seed
fake histories to create an illusion of personalization.

## Multimodal model worker

Transformers, Datasets, Evaluate, Accelerate, timm, Safetensors and Hugging Face
Hub client support model loading, data workflows and evaluation. PyTorch must
be installed separately to match the worker's CPU/GPU runtime. Model cards,
dataset licences, weight provenance and output safety must be reviewed. Do not
download arbitrary models or datasets during API startup.

## Animation worker

Manim, CairoSVG and svgwrite support programmatic mathematical/scientific
animations and vector rendering. The Manim Community installation guide
requires a suitable environment; FFmpeg and system-level rendering dependencies
must be part of a tested worker image. Do not expose arbitrary Python animation
source execution to students.

## Notebook sandbox

JupyterLab and its kernel/document tooling are for isolated ephemeral
programming workspaces only. Notebook execution is arbitrary code execution.
Use per-session containers or microVMs, no production secrets, no host mounts,
strict CPU/memory/time/disk/network limits, and automatic teardown. The public
FastAPI process must never execute student notebooks.

## Readability and multilingual access

textstat can provide approximate readability indicators; regex and python-bidi
help with Unicode and bidirectional text; Unidecode can provide transliteration
where appropriate. Never replace original text with transliteration by default.
Readability scores are language-dependent heuristics, not learner diagnoses.

## API inventory endpoint

- `GET /api/health/libraries`: all optional package groups.
- `GET /api/health/libraries?subject=chemistry`: groups relevant to a canonical
  subject ID.

The endpoint uses module discovery only. It does not import heavy libraries,
verify native dependencies, test model downloads, confirm licensing or prove
that an engine calls the package.

## Verification policy

CI validates manifest presence, API route registration and inventory behavior.
Worker builds, model-quality benchmarks, actual animation rendering and notebook
isolation require separate environment-specific tests before production rollout.
