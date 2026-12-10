# MindLoom

MindLoom is a Streamlit-based interactive learning application with reusable subject lesson engines.

## Architecture

- `app.py`: Streamlit application entry point and workspace composition.
- `src/core/`: dependency-free contracts and application errors.
- `src/config/`: environment-backed settings.
- `src/frontend/`: Streamlit UI, theme and builder components.
- `src/backend/services/`: AI, lesson orchestration, cache, rate limiting and background task queue.
- `src/data/`: typed lesson payload schema and data-boundary validation.
- `src/engines/`: subject-specific lesson generation and visual/interactive lesson logic.
- `src/ui/`, `src/ai_engine.py`, `src/cache_manager.py`, `src/rate_limiter.py`, `src/queue_manager.py`: compatibility import paths retained during migration.
- `tests/`: unit, integration-boundary and Streamlit startup tests.

## Windows setup (PowerShell)

Use Python 3.13 or 3.12 in a project-local virtual environment:

```powershell
cd D:\MindLoom
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

If Python 3.13 is not installed, use `py -3.12` instead.

Set your Groq key in your local `.env` file (never commit that file). The application can still run without a key; only deterministic built-in lessons are available in that mode.

## Run

```powershell
streamlit run app.py
```

## Test

```powershell
python -m pip check
python -m compileall -q src
python -m pytest -q
```

GitHub Actions tests Ubuntu with Python 3.12 and 3.13, plus Windows with Python 3.13.

## Optional dependency groups

Install only when enabling the related feature:

- `requirements-physics.txt`: optional Pymunk native physics simulation. The Physics engine has a pure-Python fallback.
- `requirements-chemistry.txt`: optional ChemPy chemistry helpers. RDKit and Cantera are intentionally not default dependencies because they include native components and can be installed separately when needed.
- `requirements-biology.txt`: optional Biopython / spaCy NLP extensions.
- `requirements-astronomy.txt`: optional Astropy features.
- `requirements-documents.txt`: optional DOCX and PDF processing.
- `requirements-data-science.txt`: optional Pandas / SciPy data analysis.

For example:

```powershell
python -m pip install -r requirements-physics.txt
```

Windows Application Control can block individual native extension DLLs even when pip installation succeeds. Do not disable device security policies to work around this; use the built-in pure-Python fallback or ask the device administrator to review trusted software.

## Subject engine coverage

Built-in deterministic engines currently cover Mathematics (linear/quadratic equations and graphs), Physics (projectile motion), Chemistry (equation balancing), Biology (cells, photosynthesis, ecosystems and respiration), Statistics (mean, median, mode and range), Geography (climate, rivers, maps and landforms), History (Bangladesh Liberation War overview), Economics (scarcity, opportunity cost, demand and supply), ICT (computer/network basics), and Bangla/English grammar.

Unsupported or broader topics may use the configured AI provider. The app rejects generic offline fallback lessons rather than presenting unrelated content as a subject-specific lesson.
