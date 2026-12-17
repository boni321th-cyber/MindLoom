"""Metamorphic regression tests for invariants across eight subject capabilities.

These tests compare related inputs rather than relying only on fixed examples.
All fixtures are generated in memory and are not stored as curriculum or learner data.
"""
import math
import unittest

from src.engines.global_core import GlobalCore


class EngineMetamorphicPropertyTests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()

    def run_tool(self, subject, capability, payload):
        response = self.core.route(subject, capability, payload)
        self.assertTrue(response.get("ok"), (subject, capability, response))
        self.assertEqual(response.get("status"), "executed")
        result = response.get("result")
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("ok"), (subject, capability, result))
        return result

    def test_cash_conversion_is_invariant_when_all_balances_and_flows_scale(self):
        for factor in (0.01, 0.5, 2, 10, 1000):
            with self.subTest(factor=factor):
                base = {
                    "net_credit_sales": 3650, "cost_of_goods_sold": 2920,
                    "average_receivables": 365, "average_inventory": 584,
                    "average_payables": 292, "period_days": 365,
                }
                scaled = {key: value * factor if key != "period_days" else value
                          for key, value in base.items()}
                a = self.run_tool("accounting_finance", "cash_conversion_cycle", base)
                b = self.run_tool("accounting_finance", "cash_conversion_cycle", scaled)
                for field in ("days_sales_outstanding", "days_inventory_outstanding",
                              "days_payables_outstanding", "cash_conversion_cycle_days"):
                    self.assertTrue(math.isclose(a[field], b[field], rel_tol=1e-12, abs_tol=1e-12))

    def test_palette_contrast_is_symmetric_when_foreground_and_background_swap(self):
        pairs = [
            ("#000000", "#FFFFFF"), ("#123456", "#ABCDEF"),
            ("#FF0000", "#00FF00"), ("#777777", "#EEEEEE"),
            ("#010203", "#F0E0D0"),
        ]
        for foreground, background in pairs:
            with self.subTest(foreground=foreground, background=background):
                a = self.run_tool("arts_design", "color_contrast",
                                  {"foreground": foreground, "background": background})
                b = self.run_tool("arts_design", "color_contrast",
                                  {"foreground": background, "background": foreground})
                self.assertEqual(a["contrast_ratio"], b["contrast_ratio"])
                self.assertEqual(a["wcag_aa_normal_text"], b["wcag_aa_normal_text"])
                self.assertEqual(a["wcag_aaa_normal_text"], b["wcag_aaa_normal_text"])

    def test_inventory_turnover_is_invariant_under_common_scale(self):
        for factor in (0.01, 0.25, 1, 7, 100):
            with self.subTest(factor=factor):
                base = {"cost_of_goods_sold": 1200, "opening_inventory": 100,
                        "closing_inventory": 300, "period_days": 360}
                scaled = {key: value * factor if key != "period_days" else value
                          for key, value in base.items()}
                a = self.run_tool("business_management", "inventory_turnover", base)
                b = self.run_tool("business_management", "inventory_turnover", scaled)
                for field in ("inventory_turnover", "days_inventory_outstanding", "average_inventory"):
                    self.assertTrue(math.isclose(a[field] * factor, b[field], rel_tol=1e-12, abs_tol=1e-12)
                                    if field == "average_inventory"
                                    else math.isclose(a[field], b[field], rel_tol=1e-12, abs_tol=1e-12))

    def test_thermal_expansion_scales_linearly_with_original_length(self):
        for factor in (0.1, 0.5, 2, 10, 100):
            with self.subTest(factor=factor):
                base = {"original_length_m": 4.0, "linear_expansion_per_c": 1.2e-5,
                        "temperature_change_c": 50}
                scaled = {**base, "original_length_m": base["original_length_m"] * factor}
                a = self.run_tool("engineering", "thermal_expansion", base)
                b = self.run_tool("engineering", "thermal_expansion", scaled)
                self.assertTrue(math.isclose(b["length_change_m"],
                                             a["length_change_m"] * factor, rel_tol=1e-12))
                self.assertTrue(math.isclose(b["final_length_m"],
                                             a["final_length_m"] * factor, rel_tol=1e-12))

    def test_argument_validity_is_invariant_to_premise_order_and_duplication(self):
        cases = [
            (["A -> B", "A"], "B"),
            (["A OR B", "NOT A"], "B"),
            (["A -> B", "B -> C", "A"], "C"),
            (["A AND B"], "A"),
            (["A -> B", "B"], "A"),
        ]
        for premises, conclusion in cases:
            with self.subTest(premises=premises, conclusion=conclusion):
                baseline = self.run_tool("philosophy_ethics", "propositional_argument_validity",
                                         {"premises": premises, "conclusion": conclusion})
                permuted = self.run_tool("philosophy_ethics", "propositional_argument_validity",
                                         {"premises": list(reversed(premises)), "conclusion": conclusion})
                duplicated = self.run_tool("philosophy_ethics", "propositional_argument_validity",
                                           {"premises": premises + [premises[0]],
                                            "conclusion": conclusion})
                self.assertEqual(baseline["valid"], permuted["valid"])
                self.assertEqual(baseline["valid"], duplicated["valid"])

    def test_voter_turnout_is_invariant_when_all_counts_scale(self):
        for factor in (1, 2, 5, 10, 100):
            with self.subTest(factor=factor):
                base = {"eligible_voters": 1000, "ballots_cast": 750, "invalid_ballots": 25}
                scaled = {key: value * factor for key, value in base.items()}
                a = self.run_tool("political_science", "voter_turnout", base)
                b = self.run_tool("political_science", "voter_turnout", scaled)
                self.assertEqual(a["turnout_percent"], b["turnout_percent"])
                self.assertEqual(a["valid_ballot_percent_of_cast"],
                                 b["valid_ballot_percent_of_cast"])
                self.assertEqual(b["valid_ballots"], a["valid_ballots"] * factor)

    def test_z_scores_are_invariant_to_translation_and_positive_scale(self):
        values = [2.0, 5.0, 9.0, 14.0]
        baseline = self.run_tool("psychology", "z_score_standardization", {"values": values})
        for shift, scale in ((10, 1), (-100, 1), (0, 0.25), (50, 3), (-7, 100)):
            with self.subTest(shift=shift, scale=scale):
                transformed = [shift + scale * value for value in values]
                result = self.run_tool("psychology", "z_score_standardization",
                                       {"values": transformed})
                for actual, expected in zip(result["z_scores"], baseline["z_scores"]):
                    self.assertTrue(math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-10))

    def test_gini_is_invariant_to_permutation_and_positive_scale(self):
        values = [0, 2, 5, 9, 20]
        baseline = self.run_tool("sociology_anthropology", "gini_coefficient",
                                 {"values": values})
        permutations = [list(reversed(values)), [5, 0, 20, 2, 9],
                        [9, 20, 0, 5, 2], [2, 9, 5, 20, 0]]
        for index, permutation in enumerate(permutations):
            with self.subTest(permutation=index):
                result = self.run_tool("sociology_anthropology", "gini_coefficient",
                                       {"values": permutation})
                self.assertTrue(math.isclose(result["gini_coefficient"],
                                             baseline["gini_coefficient"], abs_tol=1e-12))
        for factor in (0.1, 0.5, 2, 100):
            with self.subTest(factor=factor):
                result = self.run_tool("sociology_anthropology", "gini_coefficient",
                                       {"values": [factor * value for value in values]})
                self.assertTrue(math.isclose(result["gini_coefficient"],
                                             baseline["gini_coefficient"], abs_tol=1e-12))


if __name__ == "__main__":
    unittest.main()
