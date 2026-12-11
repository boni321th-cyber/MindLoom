import unittest
from src.engines.statistics_engine import StatisticsEngine
from src.engines.economics_engine import EconomicsEngine
from src.engines.ict_engine import ICTEngine
from src.engines.engine_registry import build_default_registry
from src.engines.execution_orchestrator import ExecutionOrchestrator
from src.engines.output_validator import EngineOutputValidator


class StatisticsEngineTests(unittest.TestCase):
    def setUp(self): self.engine = StatisticsEngine()
    def test_descriptive_statistics(self):
        r = self.engine.execute("Find mean and median. Data: 2, 4, 4, 6")
        self.assertTrue(r["ok"])
        self.assertEqual(r["result"]["mean"], 4)
        self.assertEqual(r["result"]["median"], 4)
        self.assertEqual(r["result"]["modes"], [4])
        self.assertEqual(r["result"]["population_variance"], 2)
    def test_bengali_digits(self):
        r = self.engine.execute("গড় বের করো। উপাত্ত: ২, ৪, ৬")
        self.assertTrue(r["ok"])
        self.assertEqual(r["result"]["mean"], 4)
    def test_no_mode_when_all_values_unique(self):
        r = self.engine.execute("Data: 1, 2, 3")
        self.assertEqual(r["result"]["modes"], [])
    def test_probability(self):
        r = self.engine.execute("Find probability of 3 favourable outcomes out of 10")
        self.assertTrue(r["ok"])
        self.assertEqual(r["result"]["probability"], 0.3)
    def test_invalid_probability_blocked(self):
        self.assertFalse(self.engine.execute("Probability 11 favourable outcomes out of 10")["ok"])
    def test_requires_explicit_dataset(self):
        self.assertFalse(self.engine.execute("Find the average of these numbers")["ok"])


class EconomicsEngineTests(unittest.TestCase):
    def setUp(self): self.engine = EconomicsEngine()
    def test_break_even(self):
        r = self.engine.execute("Find break-even: fixed cost 1000, selling price per unit 50, variable cost per unit 30")
        self.assertTrue(r["ok"])
        self.assertEqual(r["result"]["break_even_units_to_cover_cost"], 50)
    def test_midpoint_elasticity(self):
        r = self.engine.execute("Calculate price elasticity: price changes from 10 to 12 and quantity demanded changes from 100 to 80")
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["result"]["elasticity"], -1.2222222222, places=8)
        self.assertEqual(r["result"]["classification"], "elastic")
    def test_missing_break_even_inputs_rejected(self):
        self.assertFalse(self.engine.execute("Find break-even point")["ok"])
    def test_invalid_contribution_rejected(self):
        r = self.engine.execute("Break-even: fixed cost 100, selling price per unit 10, variable cost per unit 10")
        self.assertFalse(r["ok"])


class ICTEngineTests(unittest.TestCase):
    def setUp(self): self.engine = ICTEngine()
    def test_binary_to_decimal(self):
        r = self.engine.execute("Convert 1011 from binary to decimal")
        self.assertTrue(r["ok"])
        self.assertEqual(r["result"]["converted"], "11")
    def test_hex_to_binary(self):
        r = self.engine.execute("Convert FF from hexadecimal to binary")
        self.assertTrue(r["ok"])
        self.assertEqual(r["result"]["converted"], "11111111")
    def test_invalid_digit_for_base_rejected(self):
        self.assertFalse(self.engine.execute("Convert 102 from binary to decimal")["ok"])
    def test_ambiguous_conversion_rejected(self):
        self.assertFalse(self.engine.execute("Please explain binary numbers")["ok"])


class SubjectEngineIntegrationTests(unittest.TestCase):
    def test_registry_contains_three_executable_subject_engines(self):
        names = {item["name"] for item in build_default_registry().list_capabilities()}
        self.assertTrue({"statistics_engine", "economics_engine", "ict_engine"}.issubset(names))
    def test_statistics_question_routes_to_engine(self):
        r = ExecutionOrchestrator().execute({"ok": True, "subject": "statistics", "original_question": "Find mean. Data: 1, 2, 3"})
        self.assertTrue(r["ok"])
        self.assertEqual(r["executions"][0]["result"]["result"]["mean"], 2)
    def test_economics_question_routes_to_engine(self):
        r = ExecutionOrchestrator().execute({"ok": True, "subject": "economics", "original_question": "Break-even: fixed cost 100, selling price per unit 20, variable cost per unit 10"})
        self.assertTrue(r["ok"])
    def test_ict_question_routes_to_engine(self):
        r = ExecutionOrchestrator().execute({"ok": True, "subject": "ict", "original_question": "Convert 1001 from binary to decimal"})
        self.assertTrue(r["ok"])
    def test_validator_accepts_structured_subject_result(self):
        r = StatisticsEngine().execute("Data: 2, 4, 6")
        v = EngineOutputValidator().validate("statistics_engine", r)
        self.assertEqual(v["status"], "ready_with_checks")
    def test_statistics_wrong_mean_is_blocked_by_recomputation(self):
        r = StatisticsEngine().execute("Data: 2, 4, 6")
        r["result"]["mean"] = 99
        v = EngineOutputValidator().validate("statistics_engine", r)
        self.assertEqual(v["status"], "blocked_invalid_output")
    def test_economics_wrong_break_even_is_blocked(self):
        r = EconomicsEngine().execute("Break-even: fixed cost 100, selling price per unit 20, variable cost per unit 10")
        r["result"]["break_even_units_exact"] = 999
        v = EngineOutputValidator().validate("economics_engine", r)
        self.assertEqual(v["status"], "blocked_invalid_output")
    def test_ict_wrong_conversion_is_blocked(self):
        r = ICTEngine().execute("Convert 1011 from binary to decimal")
        r["result"]["converted"] = "12"
        v = EngineOutputValidator().validate("ict_engine", r)
        self.assertEqual(v["status"], "blocked_invalid_output")

    def test_subject_engine_output_contract_rejects_nan(self):
        v = EngineOutputValidator().validate("ict_engine", {"ok": True, "operation": "number_base_conversion",
            "result": {"converted": "2", "numeric": float("nan")}, "steps": ["done"]})
        self.assertEqual(v["status"], "blocked_invalid_output")


if __name__ == "__main__": unittest.main()
