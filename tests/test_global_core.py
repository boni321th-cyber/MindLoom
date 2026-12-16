import unittest
from unittest.mock import patch

from src.engines.global_core import GlobalCore


class _Engine:
    version = "test-1"

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = 0

    def execute(self, capability, payload):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


class GlobalCoreTests(unittest.TestCase):
    def test_engines_are_created_lazily_and_reused(self):
        core = GlobalCore()
        engine = _Engine({"ok": True, "value": 7})
        with patch("src.engines.global_core._ENGINE_FACTORIES", {"biology": lambda: engine}):
            self.assertEqual(core.health()["instantiated_subjects"], [])
            first = core.route("biology", "domain_query", {"query": "unrestricted question"})
            second = core.route("biology", "domain_query", {"query": "another question"})
        self.assertTrue(first["ok"])
        self.assertTrue(second["ok"])
        self.assertEqual(engine.calls, 2)

    def test_unknown_subject_and_invalid_arguments_are_rejected(self):
        core = GlobalCore()
        self.assertEqual(core.route("", "x", {})["status"], "invalid_subject")
        self.assertEqual(core.route("biology", "", {})["status"], "invalid_capability")
        self.assertEqual(core.route("biology", "x", [])["status"], "invalid_input")
        self.assertEqual(core.route("unknown", "x", {})["status"], "unknown_subject")

    def test_engine_exception_is_isolated_as_structured_failure(self):
        core = GlobalCore()
        engine = _Engine(error=RuntimeError("private implementation detail"))
        with patch("src.engines.global_core._ENGINE_FACTORIES", {"biology": lambda: engine}):
            result = core.route("biology", "domain_query", {"query": "question"})
        self.assertEqual(result["status"], "engine_execution_error")
        self.assertEqual(result["error"], "RuntimeError")
        self.assertNotIn("private implementation detail", str(result))

    def test_engine_cannot_spoof_router_identity_fields(self):
        core = GlobalCore()
        engine = _Engine({"ok": True, "subject": "spoofed", "engine_version": "fake"})
        with patch("src.engines.global_core._ENGINE_FACTORIES", {"biology": lambda: engine}):
            result = core.route("biology", "domain_query", {})
        self.assertEqual(result["subject"], "biology")
        self.assertEqual(result["engine_version"], "test-1")

    def test_broken_version_metadata_does_not_break_successful_execution(self):
        class BrokenVersionEngine:
            @property
            def version(self):
                raise RuntimeError("metadata unavailable")

            def execute(self, capability, payload):
                return {"ok": True, "answer": 42}

        core = GlobalCore()
        with patch("src.engines.global_core._ENGINE_FACTORIES",
                   {"biology": BrokenVersionEngine}):
            result = core.route("biology", "domain_query", {})
        self.assertTrue(result["ok"])
        self.assertEqual(result["answer"], 42)
        self.assertEqual(result["engine_version"], "unknown")

    def test_malformed_engine_output_is_rejected(self):
        core = GlobalCore()
        engine = _Engine(["not", "a", "dict"])
        with patch("src.engines.global_core._ENGINE_FACTORIES", {"biology": lambda: engine}):
            result = core.route("biology", "domain_query", {})
        self.assertEqual(result["status"], "invalid_engine_output")


    def test_all_eight_subject_engines_load_lazily_without_seed_topics(self):
        core = GlobalCore()
        expected = {
            "biology", "geography", "chemistry", "physics",
            "mathematics", "ict", "statistics", "economics",
        }
        self.assertEqual(set(core.subjects), expected)
        self.assertEqual(core.health()["instantiated_subjects"], [])
        for subject in sorted(expected):
            result = core.route(subject, "unregistered_test_capability", {})
            self.assertEqual(result["status"], "build_required", subject)
        health = core.health()
        self.assertEqual(set(health["instantiated_subjects"]), expected)
        self.assertEqual(health["uninstantiated_subjects"], [])

    def test_unknown_capability_is_a_proposal_not_an_automatic_build(self):
        core = GlobalCore()
        result = core.route("mathematics", "capability_not_registered", {})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "build_required")
        self.assertEqual(result["proposal"]["status"], "approval_required")

if __name__ == "__main__":
    unittest.main()
