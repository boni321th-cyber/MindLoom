# Unified subject engines with demand-driven production capabilities

MindLoom exposes one expert engine per subject. Biology, Geography, Chemistry,
Physics, Mathematics, ICT, Statistics and Economics are each represented by one
unified subject engine. There are no separately registered chapter engines,
topic engines or lesson engines.

## Internal organization

A subject engine owns its curriculum map, chapter/topic knowledge, subject
reasoning, teaching behavior, assessment, evidence policy and multimodal
capabilities. These are internal components and capabilities, not additional
subject-facing engines. Lessons are generated outputs of the subject engine.

## Demand-driven production engineering

The subject engine declares available internal capabilities without loading
all implementation code at startup. On demand:

1. The request planner selects a declared capability.
2. The capability loader imports/initializes only that implementation.
3. Input validation runs before execution.
4. The result contract is validated before returning a response.
5. Loaded capabilities can be reused; disabled capabilities cannot execute.

If a requested capability does not exist, the engine returns a build proposal.
It does not write and execute arbitrary code in the live process. A new
capability requires a domain specification, trusted source material, acceptance
tests, security review, human approval, and a validated deployment before it
can be activated.

## Shared Global Core

Global Core routes requests to one subject engine. Generic utilities such as
safe arithmetic, symbolic math, graphing, OCR, audio and file ingestion may be
shared when domain-compatible, but they do not replace subject expertise.
Subject-specific reasoning and verification remain owned by the subject engine.

## Coverage and honesty

A curriculum entry is not proof of an implemented capability. Report declared,
loaded and validated capability coverage separately. Do not advertise a subject
or topic as supported merely because it appears in a syllabus map.

## Current implementation scope

`DemandDrivenSubjectEngine` provides the lifecycle foundation: lazy loading,
capability manifests, required-input checks, build proposals, disable/enable,
and fail-closed result handling. It is a reusable runtime primitive, not a
claim that every subject engine or curriculum has already been implemented.


## Geography engine status (2026 NCTB textbook)

`src/engines/geography_engine.py` now provides one unified Geography engine
and a lazily loaded chapter-index capability. Its 15 chapter titles and page
ranges are transcribed from the uploaded NCTB 2026 Class 9–10 *Geography and
Environment* table of contents (PDF page 6). The chapter index is traceable,
but it is not a substitute for ingesting and verifying the full chapter text.
The engine explicitly reports `chapter_index_only` coverage and does not
pretend that every Geography topic can already be taught from verified notes.
