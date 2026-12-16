"""Contract, boundary and numerical tests for eleven new discipline tools.

All records are temporary fixtures; no curriculum or student data is seeded.
"""
import unittest

from src.engines.global_core import GlobalCore


class CrossDisciplineCapabilityTests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()

    def run_tool(self, subject, capability, payload):
        response = self.core.route(subject, capability, payload)
        self.assertTrue(response.get("ok"), (subject, capability, response))
        self.assertEqual(response["status"], "executed")
        self.assertTrue(response["result"]["ok"], response)
        return response["result"]

    def fail_tool(self, subject, capability, payload):
        response = self.core.route(subject, capability, payload)
        self.assertFalse(response.get("ok"), response)
        self.assertIn(response.get("status"), {"execution_failed", "invalid_input"})
        return response

    def test_all_eleven_source_only_engines_now_have_domain_capability(self):
        expected = {
            "accounting_finance": {"financial_ratios"},
            "arts_design": {"color_contrast"},
            "business_management": {"break_even_analysis", "unit_economics"},
            "engineering": {"axial_member_analysis"},
            "health_sports_science": {"session_training_load"},
            "history": {"chronology_audit"},
            "law": {"legal_citation_completeness"},
            "philosophy_ethics": {"argument_structure"},
            "political_science": {"dhondt_seat_allocation"},
            "psychology": {"likert_scale_score"},
            "sociology_anthropology": {"categorical_crosstab"},
        }
        for subject, expected_ids in expected.items():
            with self.subTest(subject=subject):
                manifest = self.core.route(subject, "domain_query", {"query": "temporary check"})
                self.assertTrue(manifest["ok"])
                engine = self.core._instances[subject]
                actual = {row["capability_id"] for row in engine.capability_manifest()}
                self.assertTrue(expected_ids.issubset(actual))
                self.assertEqual(engine.version, "0.1.0")

    def test_financial_ratios_and_negative_profit_are_supported(self):
        result = self.run_tool("accounting_finance", "financial_ratios", {
            "current_assets": 200, "current_liabilities": 100,
            "total_liabilities": 300, "total_equity": 150,
            "revenue": 1000, "cost_of_goods_sold": 600,
            "operating_income": -50, "net_income": -80,
        })
        self.assertEqual(result["ratios"]["current_ratio"], 2)
        self.assertEqual(result["ratios"]["gross_margin"], 0.4)
        self.assertEqual(result["ratios"]["net_margin"], -0.08)
        self.fail_tool("accounting_finance", "financial_ratios", {
            "current_assets": 200, "current_liabilities": 0,
            "total_liabilities": 300, "total_equity": 150,
            "revenue": 1000, "cost_of_goods_sold": 600,
            "operating_income": 50, "net_income": 80,
        })

    def test_wcag_contrast_known_values_and_invalid_hex(self):
        result = self.run_tool("arts_design", "color_contrast",
                               {"foreground": "#000000", "background": "#FFFFFF"})
        self.assertEqual(result["contrast_ratio"], 21)
        self.assertTrue(result["wcag_aaa_normal_text"])
        self.fail_tool("arts_design", "color_contrast",
                       {"foreground": "black", "background": "#FFFFFF"})

    def test_break_even_and_unit_economics(self):
        result = self.run_tool("business_management", "break_even_analysis", {
            "fixed_cost": 1000, "price_per_unit": 25, "variable_cost_per_unit": 15,
        })
        self.assertEqual(result["break_even_units_whole"], 100)
        self.assertEqual(result["contribution_per_unit"], 10)
        result = self.run_tool("business_management", "unit_economics", {
            "acquisition_spend": 1000, "new_customers": 100,
            "monthly_revenue_per_customer": 20,
            "monthly_variable_cost_per_customer": 8,
            "monthly_customer_churn_rate": 0.1,
        })
        self.assertEqual(result["customer_acquisition_cost"], 10)
        self.assertEqual(result["simple_steady_state_ltv"], 120)
        self.fail_tool("business_management", "break_even_analysis", {
            "fixed_cost": 100, "price_per_unit": 10, "variable_cost_per_unit": 10,
        })

    def test_axial_member_analysis_and_invalid_area(self):
        result = self.run_tool("engineering", "axial_member_analysis", {
            "axial_force_n": 10000, "cross_section_area_mm2": 100,
            "length_mm": 1000, "youngs_modulus_gpa": 200,
            "yield_strength_mpa": 250,
        })
        self.assertEqual(result["axial_stress_mpa"], 100)
        self.assertAlmostEqual(result["engineering_strain"], 0.0005)
        self.assertEqual(result["yield_safety_factor"], 2.5)
        self.fail_tool("engineering", "axial_member_analysis", {
            "axial_force_n": 10000, "cross_section_area_mm2": 0,
            "length_mm": 1000, "youngs_modulus_gpa": 200,
            "yield_strength_mpa": 250,
        })

    def test_session_rpe_training_load_is_descriptive_not_diagnostic(self):
        result = self.run_tool("health_sports_science", "session_training_load", {
            "sessions": [{"duration_minutes": 60, "session_rpe": 5},
                         {"duration_minutes": 30, "session_rpe": 8}],
        })
        self.assertEqual(result["total_session_load_arbitrary_units"], 540)
        self.assertIn("does not diagnose", result["limitations"])
        self.fail_tool("health_sports_science", "session_training_load",
                       {"sessions": [{"duration_minutes": 60, "session_rpe": 11}]})

    def test_chronology_sort_and_strict_iso_date(self):
        result = self.run_tool("history", "chronology_audit", {"events": [
            {"label": "Later", "date": "2001-02-03", "source": "Archive A"},
            {"label": "Earlier", "date": "1999-12-31", "source": "Archive B"},
        ]})
        self.assertEqual([row["label"] for row in result["events"]], ["Earlier", "Later"])
        self.fail_tool("history", "chronology_audit", {"events": [
            {"label": "Invalid date", "date": "20010203", "source": "Archive"},
        ]})

    def test_legal_citation_completeness_requires_identifier(self):
        result = self.run_tool("law", "legal_citation_completeness", {
            "jurisdiction": "Example jurisdiction", "court": "Example Court",
            "year": "2020", "case_name": "A v B", "neutral_citation": "2020 EX 1",
        })
        self.assertEqual(result["completeness"], "minimum_fields_present")
        self.assertIn("does not identify applicable law", result["limitations"])
        self.fail_tool("law", "legal_citation_completeness", {
            "jurisdiction": "Example jurisdiction", "court": "Example Court",
            "year": "2020", "case_name": "A v B",
        })

    def test_argument_structure_does_not_claim_validity(self):
        result = self.run_tool("philosophy_ethics", "argument_structure", {
            "premises": ["All supplied examples are finite.", "This example is supplied."],
            "conclusion": "This example is finite.",
            "inferential_link": "The second premise identifies the example in the first premise's domain.",
        })
        self.assertTrue(result["structure_complete"])
        self.assertIn("does not establish premise truth", result["limitations"])
        self.fail_tool("philosophy_ethics", "argument_structure", {
            "premises": [], "conclusion": "Conclusion", "inferential_link": "Link",
        })

    def test_dhondt_seat_allocation_known_distribution_and_tie(self):
        result = self.run_tool("political_science", "dhondt_seat_allocation", {
            "parties": [{"name": "A", "votes": 100},
                        {"name": "B", "votes": 80},
                        {"name": "C", "votes": 30}],
            "seats": 5,
        })
        self.assertEqual({row["name"]: row["seats"] for row in result["results"]},
                         {"A": 3, "B": 2, "C": 0})
        self.assertEqual(len(result["allocation_order"]), 5)
        self.fail_tool("political_science", "dhondt_seat_allocation", {
            "parties": [{"name": "A", "votes": True}], "seats": 2,
        })

    def test_likert_reverse_scoring_and_missing_values(self):
        result = self.run_tool("psychology", "likert_scale_score", {
            "items": [{"label": "Positive", "response": 4},
                      {"label": "Reverse", "response": 2, "reverse": True},
                      {"label": "Missing", "response": None}],
        })
        self.assertEqual(result["total_score"], 8)
        self.assertEqual(result["missing_items"], 1)
        self.assertIn("not a validated psychological instrument", result["limitations"])
        self.fail_tool("psychology", "likert_scale_score", {
            "items": [{"label": "Bad", "response": 6}],
        })

    def test_categorical_crosstab_counts_and_percentages(self):
        result = self.run_tool("sociology_anthropology", "categorical_crosstab", {
            "row_field": "group", "column_field": "choice",
            "records": [{"group": "A", "choice": "yes"},
                        {"group": "A", "choice": "yes"},
                        {"group": "A", "choice": "no"},
                        {"group": "B", "choice": "no"}],
        })
        self.assertEqual(result["total_records"], 4)
        row_a = next(row for row in result["rows"] if row["category"] == "A")
        self.assertEqual(row_a["cells"], {"no": 1, "yes": 2})
        self.assertEqual(row_a["row_percentages"]["yes"], 66.6667)
        self.fail_tool("sociology_anthropology", "categorical_crosstab", {
            "row_field": "group", "column_field": "group",
            "records": [{"group": "A"}],
        })

    def test_new_capabilities_are_lazy_and_unknown_tools_still_fail_closed(self):
        core = GlobalCore()
        response = core.route("history", "chronology_audit", {"events": [
            {"label": "Test", "date": "2020-01-01", "source": "temporary"},
        ]})
        self.assertTrue(response["ok"])
        self.assertEqual(core.health()["instantiated_subjects"], ["history"])
        unknown = core.route("history", "invented_historical_oracle", {})
        self.assertFalse(unknown["ok"])
        self.assertEqual(unknown["status"], "build_required")


if __name__ == "__main__":
    unittest.main()
