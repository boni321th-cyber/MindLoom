# MindLoom engine architecture

## Production routing policy

MindLoom has exactly **three dedicated subject engines**:

- Mathematics Engine
- Physics Engine
- Chemistry Engine

All other subjects—including Biology, Geography, ICT, Statistics, Economics,
Bangla, English, History, and general topics—are handled by one shared,
autonomous Global AI Engine. Subject buttons select context, curriculum and
relevant reusable libraries; they do not instantiate or route to separate
subject engines.

## Shared capabilities

Safe arithmetic, symbolic math utilities, graph rendering, document ingestion,
OCR, audio, diagram rendering, retrieval and output validation are reusable
capabilities. They are not additional subject engines. A shared capability may
be invoked only when the request contains validated inputs and the output
passes its contract.

## Core engine lifecycle

The Mathematics, Physics and Chemistry engines load lazily. Each exposes
internal capabilities, validates required inputs, fails closed when a
dependency is unavailable, and returns an explicit execution status. The
Global AI Engine remains responsible for natural-language teaching and lesson
generation across every subject.

## Evidence and correctness

A curriculum map or model-generated answer is not proof of source verification.
MindLoom must distinguish deterministic calculations, retrieved reviewed
evidence, and unverified model knowledge. Never fabricate citations or claim
that a calculation has been independently checked when it has not.

## Student data and security

Student-owned records are protected with Supabase Row Level Security. Client
requests must use a publishable key and the student's Auth token; server-only
secret/service-role keys must never be sent to the browser. Admin controls and
audit records are private and must be accessed only by trusted server-side
admin workflows.

## Validation status

GitHub Actions runs Python unit tests and a Next.js production build on pushes
to main. Live model benchmarks are separate because they require a configured
model secret and incur provider usage. Report benchmark totals and pass rates
only after a completed run.
