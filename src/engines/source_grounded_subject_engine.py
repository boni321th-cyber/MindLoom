"""Evidence-gated knowledge lifecycle shared by all unified subject engines.

No curriculum or sample facts are bundled. A passage is only retrievable after
an explicit, attributable review decision. Source integrity is not proof of truth.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from src.engines.demand_driven_subject_engine import CapabilitySpec, DemandDrivenSubjectEngine

_TOKEN = re.compile(r"[\w\u0980-\u09ff]+", re.UNICODE)
_MAX_INGEST_BATCH = 500
_MAX_STORED_PASSAGES = 10000
_MAX_PASSAGE_CHARS = 50000
_MAX_QUERY_TERMS = 256


class SourceGroundedSubjectEngine(DemandDrivenSubjectEngine):
    """One subject-facing engine with traceable, review-gated source knowledge."""

    def __init__(self, subject_id: str, display_name: str, version: str = "1.0") -> None:
        super().__init__(subject_id, display_name, version)
        self._knowledge: dict[str, dict[str, Any]] = {}
        self._knowledge_lock = RLock()
        self.declare_capability(CapabilitySpec(
            "domain_query",
            f"Answer-domain evidence retrieval for any {display_name} question, without a fixed topic catalogue",
            loader=lambda: self._search_knowledge,
            required_fields=("query",),
            version="1.0",
        ))
        self.declare_capability(CapabilitySpec(
            "knowledge_search",
            f"Retrieve approved, traceable {display_name} source passages",
            loader=lambda: self._search_knowledge,
            required_fields=("query",),
            version="1.0",
        ))

    def library_status(self) -> dict[str, Any]:
        """Describe optional scientific adapters without importing them at startup."""
        from src.engines.library_registry import inspect_libraries
        return inspect_libraries(self.subject_id)

    def ingest_source_passages(self, passages: list[dict[str, Any]]) -> dict[str, Any]:
        if not isinstance(passages, list):
            return {"accepted": 0, "rejected": 1, "duplicates": 0, "stored": len(self._knowledge)}
        if len(passages) > _MAX_INGEST_BATCH:
            return {"accepted": 0, "rejected": len(passages), "duplicates": 0,
                    "stored": len(self._knowledge), "status": "ingest_batch_too_large"}
        accepted = rejected = duplicates = 0
        with self._knowledge_lock:
            for item in passages:
                if not isinstance(item, dict):
                    rejected += 1
                    continue
                raw_id, raw_text = item.get("id"), item.get("text")
                source = item.get("source")
                if not isinstance(raw_id, str) or not isinstance(raw_text, str) or not isinstance(source, dict):
                    rejected += 1
                    continue
                passage_id, passage_text = raw_id.strip(), raw_text.strip()
                raw_title, raw_locator = source.get("title"), source.get("locator")
                if (not passage_id or len(passage_id) > 240 or not passage_text
                    or len(passage_text) > _MAX_PASSAGE_CHARS
                    or not isinstance(raw_title, str) or not raw_title.strip() or len(raw_title) > 240
                    or not isinstance(raw_locator, str) or not raw_locator.strip() or len(raw_locator) > 240):
                    rejected += 1
                    continue
                # Never accept an imported approval flag or caller-supplied digest.
                digest = hashlib.sha256(passage_text.encode("utf-8")).hexdigest()
                source_record = {
                    "title": str(source["title"]).strip()[:240],
                    "locator": str(source["locator"]).strip()[:240],
                }
                optional_invalid = False
                for optional in ("url", "edition", "publisher", "published_at", "document_sha256", "filename"):
                    value = source.get(optional)
                    if value is None:
                        continue
                    if not isinstance(value, str) or len(value) > 1000:
                        optional_invalid = True
                        break
                    if value.strip():
                        source_record[optional] = value.strip()
                if optional_invalid:
                    rejected += 1
                    continue
                existing = self._knowledge.get(passage_id)
                if existing:
                    if existing["content_sha256"] == digest and existing["source"] == source_record:
                        duplicates += 1
                    else:
                        rejected += 1
                    continue
                if len(self._knowledge) >= _MAX_STORED_PASSAGES:
                    rejected += 1
                    continue
                self._knowledge[passage_id] = {
                    "id": passage_id,
                    "text": passage_text,
                    "source": source_record,
                    "content_sha256": digest,
                    "review": None,
                }
                accepted += 1
        return {"accepted": accepted, "rejected": rejected, "duplicates": duplicates,
                "stored": len(self._knowledge)}

    def ingest_document_result(self, ingestion_result: dict[str, Any]) -> dict[str, Any]:
        """Ingest extracted PDF pages without auto-approving factual content."""
        if not isinstance(ingestion_result, dict) or ingestion_result.get("ok") is not True:
            return {"accepted": 0, "rejected": 1, "duplicates": 0,
                    "stored": len(self._knowledge), "status": "invalid_ingestion_result"}
        source = ingestion_result.get("source")
        pages = ingestion_result.get("pages")
        if not isinstance(source, dict) or not isinstance(pages, list):
            return {"accepted": 0, "rejected": 1, "duplicates": 0,
                    "stored": len(self._knowledge), "status": "missing_source_or_pages"}
        if len(pages) > _MAX_INGEST_BATCH:
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": len(self._knowledge), "status": "ingest_batch_too_large"}
        raw_subject = source.get("subject")
        raw_title = source.get("title")
        raw_digest = source.get("sha256")
        raw_filename = source.get("filename")
        if (raw_subject is not None and (not isinstance(raw_subject, str) or len(raw_subject) > 40)
            or not isinstance(raw_title, str) or not raw_title.strip() or len(raw_title) > 240
            or not isinstance(raw_digest, str)
            or raw_filename is not None and (not isinstance(raw_filename, str) or len(raw_filename) > 240)):
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": len(self._knowledge), "status": "invalid_source_provenance"}
        source_subject = (raw_subject or "").strip().lower()
        if source_subject and source_subject != self.subject_id:
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": len(self._knowledge), "status": "subject_mismatch"}
        title = raw_title.strip()
        document_digest = raw_digest.strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", document_digest):
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": len(self._knowledge), "status": "invalid_source_provenance"}
        passages = []
        rejected_pages = 0
        for page in pages:
            if not isinstance(page, dict) or page.get("status") != "extracted":
                rejected_pages += 1
                continue
            page_number = page.get("page")
            page_text = page.get("text")
            if (not isinstance(page_number, int) or isinstance(page_number, bool) or page_number < 1
                or not isinstance(page_text, str) or not page_text.strip()
                or len(page_text) > _MAX_PASSAGE_CHARS):
                rejected_pages += 1
                continue
            passages.append({
                "id": f"{document_digest}:page:{page_number}",
                "text": page_text,
                "source": {
                    "title": title,
                    "locator": f"page {page_number}",
                    "document_sha256": document_digest,
                    "filename": str(source.get("filename") or "")[:240],
                },
            })
        result = self.ingest_source_passages(passages)
        result["rejected"] += rejected_pages
        result["status"] = "ingested_pending_review"
        result["auto_approved"] = False
        return result

    def review_passage(self, passage_id: str, approved: bool, *, reviewer: str = "",
                       rationale: str = "") -> bool:
        if (not isinstance(passage_id, str) or not isinstance(approved, bool)
            or not isinstance(reviewer, str) or not isinstance(rationale, str)):
            return False
        reviewer = reviewer.strip()
        rationale = rationale.strip()
        if (not reviewer or not rationale or len(reviewer) > 160
            or len(rationale) > 1000 or len(passage_id) > 240):
            return False
        with self._knowledge_lock:
            passage = self._knowledge.get(passage_id)
            if passage is None:
                return False
            passage["review"] = {
                "status": "approved" if approved else "rejected",
                "reviewer": reviewer[:160],
                "rationale": rationale[:1000],
                "reviewed_at": datetime.now(timezone.utc).isoformat(),
            }
            return True

    def _search_knowledge(self, payload: dict[str, Any]) -> dict[str, Any]:
        raw_query = payload.get("query")
        if not isinstance(raw_query, str):
            return {"ok": False, "error": "query_must_be_text"}
        query = raw_query.strip()
        if not query:
            return {"ok": False, "error": "query_required"}
        if len(query) > 4096:
            return {"ok": False, "error": "query_too_long", "max_chars": 4096}
        terms = {t.casefold() for t in _TOKEN.findall(query) if len(t) > 1}
        if not terms:
            return {"ok": False, "error": "query_has_no_searchable_terms"}
        if len(terms) > _MAX_QUERY_TERMS:
            return {"ok": False, "error": "query_has_too_many_terms", "max_terms": _MAX_QUERY_TERMS}
        with self._knowledge_lock:
            candidates = []
            approved_count = 0
            for item in self._knowledge.values():
                review = item["review"]
                if not review or review["status"] != "approved":
                    continue
                approved_count += 1
                passage_terms = {t.casefold() for t in _TOKEN.findall(item["text"]) if len(t) > 1}
                overlap = len(terms & passage_terms)
                if overlap:
                    candidates.append({
                        "id": item["id"], "text": item["text"],
                        "source": dict(item["source"]),
                        "content_sha256": item["content_sha256"],
                        "review": dict(review),
                        "retrieval": {"matched_terms": overlap, "query_terms": len(terms),
                                      "coverage": round(overlap / len(terms), 3)},
                    })
        candidates.sort(key=lambda row: (row["retrieval"]["coverage"], row["retrieval"]["matched_terms"]), reverse=True)
        # All eight subject engines also query the same durable shared RAG database.
        # The in-memory passage API remains useful for isolated tests and controlled ingestion.
        shared = {"matches": [], "status": "shared_store_unavailable"}
        try:
            from src.engines.rag_knowledge_base import RAGKnowledgeBase
            shared = RAGKnowledgeBase().retrieve(query, self.subject_id, limit=20)
        except Exception as exc:
            shared = {"matches": [], "status": "shared_store_error",
                      "error": type(exc).__name__}
        if not isinstance(shared, dict):
            shared = {"matches": [], "status": "shared_store_invalid_response"}
        raw_shared_matches = shared.get("matches", [])
        if not isinstance(raw_shared_matches, list):
            raw_shared_matches = []
            shared["status"] = "shared_store_invalid_matches"
        shared_matches = []
        for item in raw_shared_matches[:20]:
            if not isinstance(item, dict):
                continue
            item_source, item_review = item.get("source"), item.get("review")
            chunk_id, content = item.get("chunk_id"), item.get("content")
            if (not isinstance(chunk_id, str) or not chunk_id
                or not isinstance(content, str) or not content
                or not isinstance(item_source, dict) or not isinstance(item_review, dict)
                or item_review.get("status") != "approved"):
                continue
            shared_matches.append({
                "id": chunk_id, "text": content,
                "source": dict(item_source), "review": dict(item_review),
                "retrieval": {"method": "shared_rag", "rank": item.get("retrieval_score")},
            })
        combined = shared_matches + candidates[:20]
        # Citation records are derived only from retrieved, reviewed passages. Keep
        # document/page provenance visible to downstream answer generation and UI.
        citations = []
        seen_sources = set()
        for match in combined:
            source = match.get("source") or {}
            citation = {
                "passage_id": match.get("id"),
                "title": source.get("title"),
                "filename": source.get("filename"),
                "locator": source.get("locator"),
                "document_sha256": source.get("document_sha256"),
                "reviewer": (match.get("review") or {}).get("reviewer"),
                "reviewed_at": (match.get("review") or {}).get("reviewed_at"),
            }
            key = (citation["passage_id"], citation["document_sha256"])
            if key not in seen_sources:
                seen_sources.add(key)
                citations.append(citation)
        has_evidence = bool(combined)
        return {
            "ok": True, "status": "evidence_found" if has_evidence else "no_approved_evidence",
            "matches": combined[:30], "citations": citations[:30],
            "coverage": "shared_persistent_rag_and_reviewed_engine_passages",
            "approved_passage_count": approved_count,
            "matched_passage_count": len(combined),
            "shared_rag_status": shared.get("status", "unknown"),
            "warning": None if has_evidence else (
                "No approved source passage matched. Do not invent subject facts; request a source."
            ),
            "verification_scope": "Attributable human review and content integrity metadata; retrieval overlap is not proof of factual truth.",
        }

    def coverage(self) -> dict[str, Any]:
        with self._knowledge_lock:
            counts = {"pending": 0, "approved": 0, "rejected": 0}
            for item in self._knowledge.values():
                status = (item["review"] or {}).get("status", "pending")
                counts[status] += 1
        return {"subject": self.subject_id, "total_passages": sum(counts.values()),
                "approved_passages": counts["approved"], "pending_passages": counts["pending"],
                "rejected_passages": counts["rejected"], "status": "source_gated"}
