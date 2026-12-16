import unittest

from src.engines.computer_science_engine import ComputerScienceEngine
from src.engines.python_static_analysis import analyze_python_source


class PythonStaticAnalysisTests(unittest.TestCase):
    def test_reports_structure_and_function_complexity(self):
        result = analyze_python_source({"code": (
            "def classify(x):\n"
            "    if x > 0 and x < 10:\n"
            "        return 'small'\n"
            "    else:\n"
            "        return 'other'\n"
        )})
        self.assertTrue(result["ok"])
        self.assertTrue(result["valid_syntax"])
        self.assertEqual(result["metrics"]["function_count"], 1)
        self.assertEqual(result["functions"][0]["name"], "classify")
        self.assertEqual(result["functions"][0]["cyclomatic_complexity"], 3)
        self.assertEqual(result["risk_summary"]["finding_count"], 0)

    def test_flags_sensitive_calls_without_executing_source(self):
        result = analyze_python_source({"code": (
            "import os\n"
            "import subprocess\n"
            "def run(user_input):\n"
            "    eval(user_input)\n"
            "    os.system('echo test')\n"
            "    subprocess.run(['echo', 'test'])\n"
        )})
        self.assertTrue(result["ok"])
        self.assertEqual(result["risk_summary"]["finding_count"], 3)
        self.assertEqual(result["risk_summary"]["highest_severity"], "critical")
        self.assertEqual(
            {finding["api"] for finding in result["findings"]},
            {"eval", "os.system", "subprocess.run"},
        )

    def test_invalid_syntax_is_reported_as_analysis_result(self):
        result = analyze_python_source({"code": "def broken(:\n    pass"})
        self.assertTrue(result["ok"])
        self.assertFalse(result["valid_syntax"])
        self.assertEqual(result["syntax_error"]["line"], 1)

    def test_rejects_non_text_and_oversized_source(self):
        self.assertEqual(analyze_python_source({"code": 123})["error"],
                         "code_must_be_non_empty_text")
        self.assertEqual(analyze_python_source({"code": "x" * 100001})["error"],
                         "source_too_large")

    def test_subject_engine_exposes_static_analysis_capability(self):
        result = ComputerScienceEngine().execute("python_static_analysis", {
            "code": "def answer():\n    return 42\n"
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["valid_syntax"], True)
        self.assertEqual(result["result"]["functions"][0]["name"], "answer")

    def test_no_fixed_curriculum_or_sample_knowledge_is_added(self):
        engine = ComputerScienceEngine()
        capability_ids = {row["capability_id"] for row in engine.capability_manifest()}
        self.assertIn("python_static_analysis", capability_ids)
        self.assertIn("domain_query", capability_ids)
        self.assertIn("knowledge_search", capability_ids)


if __name__ == "__main__":
    unittest.main()
