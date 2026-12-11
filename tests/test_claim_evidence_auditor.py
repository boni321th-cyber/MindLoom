import hashlib
import unittest

from src.engines.claim_evidence_auditor import ClaimEvidenceAuditor, extract_claims


class ClaimEvidenceAuditorTests(unittest.TestCase):
    def source(self, content):
        return {
            "title": "Photosynthesis",
            "url": "https://en.wikipedia.org/wiki/Photosynthesis",
            "content": content,
            "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        }

    def test_extracts_prose_and_list_claims_not_headings_or_code(self):
        response = {"blocks": [
            {"type": "heading", "content": "Photosynthesis"},
            {"type": "paragraph", "content": "Green plants use sunlight to make glucose. This process stores chemical energy."},
            {"type": "bullet_list", "items": ["Chlorophyll absorbs light energy for photosynthesis."]},
            {"type": "code", "content": "print('hello')"},
        ]}
        claims = extract_claims(response)
        self.assertEqual(len(claims), 3)
        self.assertIn("Green plants use sunlight", claims[0])

    def test_marks_overlap_as_candidate_not_verified_truth(self):
        content = "Green plants use sunlight to make glucose during photosynthesis."
        result = ClaimEvidenceAuditor().audit(
            ["Green plants use sunlight to make glucose during photosynthesis."],
            [self.source(content)],
        )
        self.assertEqual(result["claims"][0]["status"], "text_overlap_candidate")
        self.assertFalse(result["independent_truth_verification"])
        self.assertIn("cannot establish", result["warning"])

    def test_missing_numeric_value_is_not_supported(self):
        source = self.source("The process occurs in green plants and uses sunlight to make glucose.")
        result = ClaimEvidenceAuditor().audit(
            ["Green plants use sunlight and produce 42 units of glucose in this process."],
            [source],
        )
        self.assertEqual(result["claims"][0]["status"], "not_sufficiently_supported_by_retrieved_text")
        self.assertIn("42", result["claims"][0]["best_source"]["numeric_values_missing_from_source"])

    def test_rejects_bad_hash_and_unapproved_host(self):
        bad_hash = self.source("A sufficiently long piece of source text for this test.")
        bad_hash["sha256"] = "incorrect"
        bad_host = self.source("A sufficiently long piece of source text for this test.")
        bad_host["url"] = "https://example.org/article"
        result = ClaimEvidenceAuditor().audit(["A sufficiently long piece of source text."], [bad_hash, bad_host])
        self.assertEqual(result["integrity_checked_sources"], 0)
        self.assertEqual(result["rejected_sources"], 2)
        self.assertEqual(result["claims"][0]["status"], "no_integrity_checked_source")

    def test_empty_claim_list_is_safe(self):
        result = ClaimEvidenceAuditor().audit([], [])
        self.assertEqual(result["status"], "no_claims")
        self.assertEqual(result["claims"], [])


if __name__ == "__main__":
    unittest.main()
