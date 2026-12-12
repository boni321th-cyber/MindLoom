# PDF, Textbook and OCR Ingestion

PDFKnowledgeIngestion extracts PDF pages independently and retains one-based page citations. It enforces a 25 MiB input limit and a maximum of 500 pages. Encrypted, malformed, unsupported and dependency-missing inputs return explicit statuses.

Scanned pages are marked ocr_required unless an OCR callback is explicitly supplied. The callback receives (page_object, one_based_page_number) and must return text. OCR exceptions are isolated to that page and reported as ocr_failed. No OCR provider, language pack, or binary is assumed to exist in production.

Every successful result is labelled ingested_not_verified. Extraction, OCR, hashes and page references preserve provenance; they do not prove correctness, teacher approval, textbook edition or syllabus alignment. A later review workflow must attach reviewer identity, review date and curriculum mapping.
