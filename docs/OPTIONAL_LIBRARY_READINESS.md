# Optional Library Runtime Readiness

## Purpose

`src/engines/library_readiness.py` provides a lightweight inventory of optional
Python packages declared in `requirements-optional/`. It uses
`importlib.util.find_spec` and does not import package code, download models,
load native libraries, or start external services.

The inventory is exposed by `GET /api/health` under
`optional_library_readiness`. A caller may also use
`library_readiness("chemistry")` internally to filter by subject.

## How to read the status

- `available=true`: Python can discover the package module in this runtime.
- `available=false`: the module is not discoverable or its spec lookup failed.
- `execution_location`: suggested deployment boundary (API, worker, audio,
  retrieval, engineering, geospatial or vision worker).
- `available_count`: number of discoverable modules in that group.

This is deliberately **not** an adapter-integration status. A package can be
installed but unused by an engine. A module can be discoverable while failing
at import time because of missing DLLs, native libraries, data files or models.
The readiness endpoint does not certify compatibility, licence rights, model
availability, scientific validity or production readiness.

## Deployment policy for Render

Keep `requirements.txt` as the small API runtime. Install optional groups only
on a worker that actually uses them. Do not install all groups into the web
service. Native-heavy stacks (RDKit, Cantera, GIS, PySpice, PyTorch/EasyOCR,
faster-whisper and astronomy packages) need separate build/runtime validation.
Browser packages and external APIs are not checked by Python module discovery.

## Adding a package

1. Add a pinned, bounded dependency to the appropriate
   `requirements-optional/*.txt` group.
2. Add its import-module mapping and intended subject/deployment group to
   `_LIBRARY_GROUPS`.
3. Add a real adapter that calls the library behind validated engine inputs.
4. Add deterministic tests for adapter output and failure behavior.
5. Verify the worker's OS/Python wheels, model/data downloads, licensing and
   resource limits before deployment.
6. Update the README and this catalogue. Do not mark the library integrated
   merely because it appears in a manifest or readiness response.

No curriculum chapters, topics or sample knowledge are bundled by this module.
