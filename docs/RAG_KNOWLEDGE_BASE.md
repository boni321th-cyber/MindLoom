# MindLoom shared Knowledge / RAG

## Design

MindLoom has one persistent RAG store shared by all unified subject engines. It does not contain bundled sample facts, demo lessons, chapters, or topics. A new installation starts with an empty database.

- Storage: SQLite with WAL mode and FTS5 full-text indexing when the runtime supports it.
- Fallback: deterministic lexical retrieval when FTS5 is unavailable.
- Ingestion: PDF, DOCX, TXT and Markdown.
- Chunking: overlapping text chunks retain document filename and page/paragraph locator.
- Provenance: SHA-256 of the original file and each extracted chunk.
- Review: every new chunk starts as `pending`; only an explicit reviewer decision makes it searchable.
- Retrieval: subject-specific chunks plus `general` chunks are eligible for a subject query.
- Citations: retrieved chunks retain title, filename, locator, document digest and reviewer.
- Conflict detection: potentially inconsistent numeric values or negation polarity across overlapping passages are flagged for contextual review; this is a warning, not an automated truth verdict.

## Runtime configuration

By default the database is created at:

`data/knowledge/mindloom_rag.sqlite3`

Set `MINDLOOM_RAG_DB` to a durable writable path before starting Streamlit or the application service. For container hosting, mount a persistent volume and point this variable into that mount. An ephemeral container filesystem is not durable across redeployments.

Example PowerShell:

```powershell
$env:MINDLOOM_RAG_DB = "D:\MindLoomData\mindloom_rag.sqlite3"
streamlit run app.py
```

## Upload and review workflow

1. Use the **ডকুমেন্ট আপলোড** control in the workspace.
2. Select a subject or leave it as general/shared knowledge.
3. Upload a PDF, DOCX, TXT or Markdown file.
4. MindLoom extracts text, computes hashes and stores chunks as pending.
5. Inspect the original source and its page/paragraph references.
6. Enter reviewer identity and a review rationale, then approve or reject the document.
7. Only approved chunks enter RAG retrieval and answer context.

Scanned PDF pages with no selectable text are recorded as requiring OCR and are not silently treated as extracted content. OCR is not yet included.

## Empty knowledge behavior

An empty RAG database is a valid state. Upload/review controls and subject engines remain available. The answer generator is instructed not to fabricate citations or claim textbook verification when no approved evidence exists. It may still perform self-contained calculations, formal transformations, and translation; general model knowledge must be labeled unverified.

## Operational notes

- Back up the SQLite database and its WAL state using SQLite's backup API or a clean application shutdown.
- The default local SQLite file is ignored by Git; never commit student documents or private source material.
- This is a single shared knowledge space, not a per-student multi-tenant access-control system. Do not upload confidential student records until tenant isolation and access policy are implemented.
- Retrieval relevance and SHA-256 integrity do not prove factual correctness. Human review is an ingestion gate, not a guarantee of truth.
