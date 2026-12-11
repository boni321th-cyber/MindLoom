import hashlib
import unittest
from datetime import datetime, timezone
from urllib.parse import urlparse

from src.engines.evidence_verifier import EvidenceVerifier
from src.engines.trusted_source_retriever import TrustedSourceRetriever


class FakeResponse:
    status = 200
    def __init__(self, payload):
        import json
        self.raw = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1): return self.raw[:size]


class TrustedSourceTests(unittest.TestCase):
    def test_selects_bengali_wikipedia_for_bengali_query(self):
        seen = []
        def opener(request, timeout):
            seen.append((urlparse(request.full_url).hostname, timeout))
            return FakeResponse({"query": {"pages": []}})
        result = TrustedSourceRetriever(opener=opener, clock=lambda: 1_800_000_000).retrieve("বাংলাদেশের নদী")
        self.assertTrue(result["ok"])
        self.assertEqual(seen[0][0], "bn.wikipedia.org")

    def test_returns_source_with_hash_revision_and_canonical_url(self):
        now = 1_800_000_000
        extract = "Photosynthesis is the process by which green plants use sunlight to synthesize food. " * 3
        payload = {"query": {"pages": [{
            "title": "Photosynthesis", "fullurl": "https://en.wikipedia.org/wiki/Photosynthesis",
            "extract": extract, "revisions": [{"timestamp": "2026-12-01T00:00:00Z"}],
        }]}}
        result = TrustedSourceRetriever(opener=lambda *a, **k: FakeResponse(payload), clock=lambda: now).retrieve("photosynthesis")
        self.assertTrue(result["ok"])
        source = result["sources"][0]
        self.assertEqual(source["domain"], "en.wikipedia.org")
        self.assertEqual(len(source["sha256"]), 64)
        self.assertEqual(source["freshness"], "known")

    def test_future_revision_timestamp_is_not_marked_fresh(self):
        payload = {"query": {"pages": [{
            "title": "Future", "fullurl": "https://en.wikipedia.org/wiki/Future",
            "extract": "A sufficiently long source extract for the future date test. " * 4,
            "revisions": [{"timestamp": "2030-01-01T00:00:00Z"}],
        }]}}
        result = TrustedSourceRetriever(opener=lambda *a, **k: FakeResponse(payload), clock=lambda: 1_800_000_000).retrieve("future date")
        self.assertIsNone(result["sources"][0]["age_days"])
        self.assertEqual(result["sources"][0]["freshness"], "unknown")

    def test_rejects_untrusted_result_url(self):
        payload = {"query": {"pages": [{
            "title": "Bad", "fullurl": "https://evil.example/wiki/Bad",
            "extract": "A sufficiently long piece of content. " * 8,
            "revisions": [{"timestamp": "2026-12-01T00:00:00Z"}],
        }]}}
        result = TrustedSourceRetriever(opener=lambda *a, **k: FakeResponse(payload)).retrieve("bad source")
        self.assertEqual(result["sources"], [])

    def test_network_error_is_transparent(self):
        result = TrustedSourceRetriever(opener=lambda *a, **k: (_ for _ in ()).throw(TimeoutError())).retrieve("photosynthesis")
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "source_unavailable")
        self.assertEqual(result["sources"], [])


class EvidenceVerifierTests(unittest.TestCase):
    def test_checks_allowlist_hash_and_claim_overlap(self):
        content = "Photosynthesis allows green plants to use sunlight to produce glucose and oxygen."
        source = {
            "url": "https://en.wikipedia.org/wiki/Photosynthesis",
            "content": content,
            "sha256": hashlib.sha256(content.encode()).hexdigest(),
            "age_days": 5,
            "title": "Photosynthesis",
        }
        result = EvidenceVerifier().verify([source], ["Green plants use sunlight to produce glucose"])
        self.assertTrue(result["ok"])
        self.assertTrue(result["results"][0]["claim_checks"][0]["lexically_supported"])
        self.assertEqual(result["results"][0]["freshness"], "fresh")

    def test_flags_tampered_content_and_disallowed_host(self):
        source = {
            "url": "https://evil.example/article", "content": "Some text",
            "sha256": "bad", "age_days": 2,
        }
        result = EvidenceVerifier().verify([source])
        self.assertFalse(result["ok"])
        self.assertFalse(result["results"][0]["host_allowed"])
        self.assertFalse(result["results"][0]["content_hash_valid"])


if __name__ == "__main__":
    unittest.main()
