"""Tests for passing validated subject-engine calculations into teacher lessons."""
import json
import unittest

from src.ai_engine import AIEngine, format_engine_context


class EngineLessonContextTests(unittest.TestCase):
    def _execution(self, *, status="ready_with_checks", allowed=True, ok=True, result=None):
        return {
            "subject": "physics",
            "executions": [{
                "ok": ok,
                "name": "linear_kinematics",
                "result": result or {"ok": True, "final_velocity_m_s": 10.0, "displacement_m": 25.0},
                "release_status": status,
                "validation": {
                    "display_allowed": allowed,
                    "release_decision": status,
                    "checks": ["kinematics_recomputed"],
                    "warning": "Independent recomputation passed; general factual truth is not established.",
                },
            }],
        }

    def test_only_successful_display_allowed_engine_outputs_are_formatted(self):
        encoded = format_engine_context(self._execution())
        self.assertTrue(encoded)
        payload = json.loads(encoded)
        self.assertEqual(payload[0]["capability"], "linear_kinematics")
        self.assertEqual(payload[0]["result"]["final_velocity_m_s"], 10.0)

    def test_failed_or_blocked_engine_outputs_are_never_passed_to_the_teacher(self):
        self.assertEqual(format_engine_context(self._execution(ok=False)), "")
        self.assertEqual(format_engine_context(self._execution(allowed=False)), "")
        self.assertEqual(format_engine_context({"executions": [{"ok": True, "result": {"x": 1}}]}), "")

    def test_context_is_bounded_and_rejects_non_finite_values(self):
        self.assertEqual(format_engine_context(self._execution(), max_chars=10), "")
        self.assertEqual(format_engine_context(self._execution(result={"value": float("nan")})), "")

    def test_review_status_and_warning_are_preserved_for_transparent_teaching(self):
        payload = json.loads(format_engine_context(self._execution(status="needs_review")))
        self.assertEqual(payload[0]["release_status"], "needs_review")
        self.assertIn("not established", payload[0]["warning"])

    def test_prompt_receives_computation_as_non_citation_context(self):
        context = format_engine_context(self._execution())
        _, prompt = AIEngine()._build_prompt(
            "physics", "calculate final velocity", "Bengali", "beginner",
            engine_context=context,
        )
        self.assertIn("VALIDATED SUBJECT-ENGINE COMPUTATION", prompt)
        self.assertIn("not a source citation", prompt)
        self.assertIn("kinematics_recomputed", prompt)
        self.assertIn("do not invent sources", prompt.lower())

    def test_prompt_warns_when_domain_result_needs_review(self):
        context = format_engine_context(self._execution(status="needs_review"))
        _, prompt = AIEngine()._build_prompt(
            "physics", "explain this result", "English", "intermediate",
            engine_context=context,
        )
        self.assertIn("needs_review", prompt)
        self.assertIn("not been independently verified", prompt)


if __name__ == "__main__":
    unittest.main()