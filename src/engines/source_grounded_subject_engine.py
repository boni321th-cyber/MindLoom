"""Evidence-gated knowledge lifecycle shared by all unified subject engines.

No curriculum or sample facts are bundled. A passage is only retrievable after
an explicit, attributable review decision. Source integrity is not proof of truth.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable

from src.engines.demand_driven_subject_engine import CapabilitySpec, DemandDrivenSubjectEngine

_MAX_INGEST_BATCH_CHARS = 5_000_000
_MAX_STORED_PASSAGES = 10_000
_MAX_STORED_CHARS = 50_000_000
_TOKEN = re.compile(r"[\w\u0980-\u09ff]+", re.UNICODE)


class SourceGroundedSubjectEngine(DemandDrivenSubjectEngine):
    """One subject-facing engine with traceable, review-gated source knowledge."""

    def __init__(
        self,
        subject_id: str,
        display_name: str,
        version: str = "1.0",
        *,
        reviewer_authorizer: Callable[[str, str, bool, str], bool] | None = None,
    ) -> None:
        super().__init__(subject_id, display_name, version)
        # A trusted server boundary must inject authorization; default deny.
        self._reviewer_authorizer = reviewer_authorizer
        self._knowledge: dict[str, dict[str, Any]] = {}
        self._knowledge_chars = 0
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

    def configure_reviewer_authorizer(
        self,
        authorizer: Callable[[str, str, bool, str], bool] | None,
    ) -> None:
        """Configure a trusted server-side reviewer policy; None restores default-deny."""
        if authorizer is not None and not callable(authorizer):
            raise TypeError("reviewer_authorizer must be callable or None")
        with self._knowledge_lock:
            self._reviewer_authorizer = authorizer

    def ingest_source_passages(self, passages: list[dict[str, Any]]) -> dict[str, Any]:
        """Store bounded, typed source records as pending review; never coerce input."""
        if not isinstance(passages, list) or len(passages) > 1000:
            with self._knowledge_lock:
                stored = len(self._knowledge)
            return {"accepted": 0, "rejected": 1, "duplicates": 0, "stored": stored}
        accepted = rejected = duplicates = 0
        batch_chars = 0
        with self._knowledge_lock:
            for item in passages:
                if not isinstance(item, dict):
                    rejected += 1
                    continue
                passage_id = item.get("id")
                passage_text = item.get("text")
                source = item.get("source")
                if (not isinstance(passage_id, str) or not passage_id.strip()
                    or len(passage_id) > 256
                    or not isinstance(passage_text, str) or not passage_text.strip()
                    or len(passage_text) > 200_000
                    or not isinstance(source, dict)):
                    rejected += 1
                    continue
                title = source.get("title")
                locator = source.get("locator")
                if (not isinstance(title, str) or not title.strip() or len(title) > 240
                    or not isinstance(locator, str) or not locator.strip() or len(locator) > 240):
                    rejected += 1
                    continue
                optional_fields = ("url", "edition", "publisher", "published_at",
                                   "document_sha256", "filename")
                optional_values = {key: source.get(key) for key in optional_fields}
                if any(value is not None and
                       (not isinstance(value, str) or len(value) > 1000)
                       for value in optional_values.values()):
                    rejected += 1
                    continue
                passage_id = passage_id.strip()
                passage_text = passage_text.strip()
                passage_chars = len(passage_text)
                if batch_chars + passage_chars > _MAX_INGEST_BATCH_CHARS:
                    rejected += 1
                    continue
                digest = hashlib.sha256(passage_text.encode("utf-8")).hexdigest()
                source_record = {"title": title.strip(), "locator": locator.strip()}
                for key, value in optional_values.items():
                    if value is not None and value.strip():
                        source_record[key] = value.strip()
                existing = self._knowledge.get(passage_id)
                if existing:
                    if existing["content_sha256"] == digest and existing["source"] == source_record:
                        duplicates += 1
                    else:
                        rejected += 1
                    continue
                if (len(self._knowledge) >= _MAX_STORED_PASSAGES
                        or self._knowledge_chars + passage_chars > _MAX_STORED_CHARS):
                    rejected += 1
                    continue
                self._knowledge[passage_id] = {
                    "id": passage_id, "text": passage_text, "source": source_record,
                    "content_sha256": digest, "review": None,
                }
                self._knowledge_chars += passage_chars
                batch_chars += passage_chars
                accepted += 1
            stored = len(self._knowledge)
        return {"accepted": accepted, "rejected": rejected, "duplicates": duplicates,
                "stored": stored}

    def ingest_document_result(self, ingestion_result: dict[str, Any]) -> dict[str, Any]:
        """Ingest extracted PDF pages without coercing fields or auto-approving facts."""
        if not isinstance(ingestion_result, dict) or ingestion_result.get("ok") is not True:
            with self._knowledge_lock:
                stored = len(self._knowledge)
            return {"accepted": 0, "rejected": 1, "duplicates": 0,
                    "stored": stored, "status": "invalid_ingestion_result"}
        source = ingestion_result.get("source")
        pages = ingestion_result.get("pages")
        if not isinstance(source, dict) or not isinstance(pages, list) or len(pages) > 1000:
            with self._knowledge_lock:
                stored = len(self._knowledge)
            return {"accepted": 0, "rejected": 1, "duplicates": 0,
                    "stored": stored, "status": "missing_or_invalid_source_or_pages"}
        source_subject = source.get("subject", "")
        if not isinstance(source_subject, str):
            with self._knowledge_lock:
                stored = len(self._knowledge)
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": stored, "status": "invalid_source_subject"}
        source_subject = source_subject.strip().lower()
        if source_subject and source_subject != self.subject_id:
            with self._knowledge_lock:
                stored = len(self._knowledge)
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": stored, "status": "subject_mismatch"}
        title = source.get("title")
        document_digest = source.get("sha256")
        filename = source.get("filename", "")
        if (not isinstance(title, str) or not title.strip() or len(title) > 240
            or not isinstance(document_digest, str)
            or not re.fullmatch(r"[a-fA-F0-9]{64}", document_digest)
            or not isinstance(filename, str) or len(filename) > 240):
            with self._knowledge_lock:
                stored = len(self._knowledge)
            return {"accepted": 0, "rejected": len(pages), "duplicates": 0,
                    "stored": stored, "status": "invalid_source_provenance"}
        passages = []
        rejected_pages = 0
        extracted_chars = 0
        for page in pages:
            if not isinstance(page, dict) or page.get("status") != "extracted":
                rejected_pages += 1
                continue
            page_number = page.get("page")
            page_text = page.get("text")
            if (isinstance(page_number, bool) or not isinstance(page_number, int)
                or page_number < 1 or not isinstance(page_text, str)
                or not page_text.strip() or len(page_text) > 200_000):
                rejected_pages += 1
                continue
            if extracted_chars + len(page_text) > _MAX_INGEST_BATCH_CHARS:
                rejected_pages += 1
                continue
            extracted_chars += len(page_text)
            passages.append({
                "id": f"{document_digest.lower()}:page:{page_number}",
                "text": page_text,
                "source": {"title": title, "locator": f"page {page_number}",
                           "document_sha256": document_digest.lower(), "filename": filename},
            })
        result = self.ingest_source_passages(passages)
        result["rejected"] += rejected_pages
        result["status"] = "ingested_pending_review"
        result["auto_approved"] = False
        return result

    def review_passage(self, passage_id: str, approved: bool, *, reviewer: str = "",
                       rationale: str = "") -> bool:
        if not isinstance(approved, bool):
            return False
        if not isinstance(passage_id, str) or not passage_id.strip() or len(passage_id) > 256:
            return False
        if not isinstance(reviewer, str) or not isinstance(rationale, str):
            return False
        reviewer = reviewer.strip()
        rationale = rationale.strip()
        if not reviewer or len(reviewer) > 160 or not rationale or len(rationale) > 1000:
            return False
        authorizer = self._reviewer_authorizer
        if authorizer is None:
            return False
        try:
            authorized = authorizer(reviewer, passage_id, approved, rationale)
        except Exception:
            return False
        if authorized is not True:
            return False
        with self._knowledge_lock:
            # Authorization may be revoked/reconfigured while the callback runs.
            # Do not commit a review using a policy that is no longer active.
            if self._reviewer_authorizer is not authorizer:
                return False
            passage = self._knowledge.get(passage_id)
            if passage is None:
                return False
            passage["review"] = {
                "status": "approved" if approved else "rejected",
                "reviewer": reviewer,
                "rationale": rationale,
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
        # Every dedicated subject engine also queries the same shared RAG database.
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
            chunk_id = item.get("chunk_id")
            content = item.get("content")
            source = item.get("source")
            review = item.get("review")
            if (not isinstance(chunk_id, str) or not chunk_id.strip()
                    or not isinstance(content, str) or not content.strip()
                    or len(content) > 200_000
                    or not isinstance(source, dict) or not isinstance(review, dict)):
                continue
            shared_matches.append({
                "id": chunk_id, "text": content,
                "source": dict(source), "review": dict(review),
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
