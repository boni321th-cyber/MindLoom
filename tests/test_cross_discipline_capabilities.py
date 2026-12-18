"""Contract, boundary and numerical tests for eleven new discipline tools.

All records are temporary fixtures; no curriculum or student data is seeded.
"""
import math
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
            "accounting_finance": {"financial_ratios", "straight_line_depreciation"},
            "arts_design": {"color_contrast", "hsl_color_harmony"},
            "business_management": {"break_even_analysis", "unit_economics", "discounted_cash_flow"},
            "engineering": {"axial_member_analysis", "simply_supported_beam_center_load"},
            "health_sports_science": {"session_training_load", "weekly_training_load_summary"},
            "history": {"chronology_audit", "timeline_interval_analysis"},
            "law": {"legal_citation_completeness", "irac_structure_check"},
            "philosophy_ethics": {"argument_structure", "propositional_truth_table"},
            "political_science": {"dhondt_seat_allocation", "largest_remainder_allocation"},
            "psychology": {"likert_scale_score", "cronbach_alpha"},
            "sociology_anthropology": {"categorical_crosstab", "shannon_diversity"},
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
        fractional_customers = self.core.route("business_management", "unit_economics", {
            "acquisition_spend": 100, "new_customers": 2.5,
            "monthly_revenue_per_customer": 20,
            "monthly_variable_cost_per_customer": 8,
            "monthly_customer_churn_rate": 0.1,
        })
        self.assertFalse(fractional_customers.get("ok"), fractional_customers)
        self.assertEqual(
            fractional_customers.get("result", {}).get("error"),
            "new_customers_must_be_integer",
        )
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


    def test_straight_line_depreciation_reference_and_boundaries(self):
        result = self.run_tool("accounting_finance", "straight_line_depreciation", {
            "asset_cost": 10000, "salvage_value": 1000, "useful_life_years": 3,
        })
        self.assertEqual(result["annual_depreciation"], 3000)
        self.assertEqual(result["monthly_depreciation"], 250)
        self.fail_tool("accounting_finance", "straight_line_depreciation", {
            "asset_cost": 1000, "salvage_value": 1001, "useful_life_years": 5,
        })

    def test_hsl_harmony_reference_and_wcag_large_text(self):
        result = self.run_tool("arts_design", "hsl_color_harmony", {"color": "#FF0000"})
        self.assertEqual(result["harmonies"]["complementary"], ["#00FFFF"])
        self.assertEqual(result["harmonies"]["triadic"], ["#00FF00", "#0000FF"])
        contrast = self.run_tool("arts_design", "color_contrast", {
            "foreground": "#767676", "background": "#FFFFFF",
        })
        self.assertTrue(contrast["wcag_aa_normal_text"])
        self.assertTrue(contrast["wcag_aaa_large_text"])
        self.fail_tool("arts_design", "hsl_color_harmony", {"color": "red"})

    def test_discounted_cash_flow_reference_and_zero_rate(self):
        result = self.run_tool("business_management", "discounted_cash_flow", {
            "initial_investment": 100, "cash_flows": [60, 60], "discount_rate": 0.1,
        })
        self.assertAlmostEqual(result["net_present_value"], 4.1322314049)
        zero = self.run_tool("business_management", "discounted_cash_flow", {
            "initial_investment": 100, "cash_flows": [50, 50], "discount_rate": 0,
        })
        self.assertEqual(zero["net_present_value"], 0)
        self.fail_tool("business_management", "discounted_cash_flow", {
            "initial_investment": 100, "cash_flows": [], "discount_rate": 0.1,
        })

    def test_zero_churn_unit_economics_is_explicitly_unbounded(self):
        result = self.run_tool("business_management", "unit_economics", {
            "acquisition_spend": 100, "new_customers": 10,
            "monthly_revenue_per_customer": 20,
            "monthly_variable_cost_per_customer": 8,
            "monthly_customer_churn_rate": 0,
        })
        self.assertIsNone(result["simple_steady_state_ltv"])
        self.assertEqual(result["ltv_status"], "unbounded_when_churn_is_zero")

    def test_simply_supported_beam_reference_and_invalid_geometry(self):
        result = self.run_tool("engineering", "simply_supported_beam_center_load", {
            "point_load_n": 1000, "span_m": 2,
            "youngs_modulus_gpa": 200, "second_moment_mm4": 1_000_000,
        })
        self.assertEqual(result["support_reaction_each_n"], 500)
        self.assertEqual(result["maximum_bending_moment_n_m"], 500)
        self.assertAlmostEqual(result["maximum_midspan_deflection_mm"], 0.8333333333)
        self.fail_tool("engineering", "simply_supported_beam_center_load", {
            "point_load_n": 1000, "span_m": 2,
            "youngs_modulus_gpa": 0, "second_moment_mm4": 1_000_000,
        })

    def test_propositional_logic_truth_table_and_code_rejection(self):
        result = self.run_tool("philosophy_ethics", "propositional_truth_table", {
            "expression": "(A AND B) -> A",
        })
        self.assertEqual(result["classification"], "tautology")
        self.assertEqual(len(result["rows"]), 4)
        self.fail_tool("philosophy_ethics", "propositional_truth_table", {
            "expression": "__import__('os').system('whoami')",
        })
        self.fail_tool("philosophy_ethics", "propositional_truth_table", {
            "expression": "AAND B",
        })

    def test_largest_remainder_allocation_reference_and_integer_votes(self):
        result = self.run_tool("political_science", "largest_remainder_allocation", {
            "parties": [{"name": "A", "votes": 100}, {"name": "B", "votes": 80},
                        {"name": "C", "votes": 30}], "seats": 5,
        })
        self.assertEqual({row["name"]: row["seats"] for row in result["results"]},
                         {"A": 2, "B": 2, "C": 1})
        self.fail_tool("political_science", "largest_remainder_allocation", {
            "parties": [{"name": "A", "votes": 10.5}], "seats": 2,
        })

    def test_cronbach_alpha_perfect_consistency_and_degenerate_matrix(self):
        result = self.run_tool("psychology", "cronbach_alpha", {
            "responses": [[1, 1], [2, 2], [3, 3], [4, 4]],
        })
        self.assertAlmostEqual(result["cronbach_alpha"], 1.0)
        self.assertEqual(result["respondent_count"], 4)
        self.fail_tool("psychology", "cronbach_alpha", {
            "responses": [[1, 1], [1, 1], [1, 1]],
        })

    def test_shannon_diversity_balanced_and_single_category(self):
        result = self.run_tool("sociology_anthropology", "shannon_diversity", {
            "counts": {"A": 1, "B": 1},
        })
        self.assertAlmostEqual(result["shannon_entropy_nats"], 0.69314718056)
        self.assertAlmostEqual(result["effective_number_of_categories"], 2)
        single = self.run_tool("sociology_anthropology", "shannon_diversity", {
            "counts": {"A": 10, "B": 0},
        })
        self.assertEqual(single["shannon_entropy_nats"], 0)
        self.assertEqual(single["effective_number_of_categories"], 1)


    def test_election_allocations_use_exact_integer_arithmetic(self):
        huge = 10 ** 300
        dhondt = self.run_tool("political_science", "dhondt_seat_allocation", {
            "parties": [{"name": "A", "votes": huge}, {"name": "B", "votes": huge}],
            "seats": 3,
        })
        self.assertEqual({row["name"]: row["seats"] for row in dhondt["results"]},
                         {"A": 2, "B": 1})
        self.assertEqual(dhondt["allocation_order"][0]["quotient"],
                         {"numerator": huge, "denominator": 1})
        largest = self.run_tool("political_science", "largest_remainder_allocation", {
            "parties": [{"name": "A", "votes": huge}, {"name": "B", "votes": huge}],
            "seats": 3,
        })
        self.assertEqual({row["name"]: row["seats"] for row in largest["results"]},
                         {"A": 2, "B": 1})

    def test_axial_analysis_rejects_nonfinite_derived_safety_factor(self):
        self.fail_tool("engineering", "axial_member_analysis", {
            "axial_force_n": 1e-320, "cross_section_area_mm2": 1,
            "length_mm": 1, "youngs_modulus_gpa": 200,
            "yield_strength_mpa": 250,
        })

    def test_financial_ratios_fail_closed_on_overflow(self):
        self.fail_tool("accounting_finance", "financial_ratios", {
            "current_assets": 1e308, "current_liabilities": 1e-308,
            "total_liabilities": 1, "total_equity": 1,
            "revenue": 1, "cost_of_goods_sold": 0,
            "operating_income": 1, "net_income": 1,
        })



    def test_weekly_training_load_is_stable_for_large_finite_values(self):
        values = [1e154, 2e154, 3e154, 4e154, 5e154, 6e154, 7e154]
        result = self.run_tool("health_sports_science", "weekly_training_load_summary", {
            "daily_loads": values,
        })
        scaled = [value / 1e154 for value in values]
        scaled_mean = sum(scaled) / 7
        expected_sd_scaled = math.sqrt(
            sum((value - scaled_mean) ** 2 for value in scaled) / 7
        )
        self.assertTrue(math.isfinite(result["population_standard_deviation"]), result)
        self.assertAlmostEqual(
            result["population_standard_deviation"] / 1e154,
            expected_sd_scaled,
            places=12,
        )

    def test_gini_is_scale_stable_when_raw_population_sum_overflows(self):
        base = self.run_tool("sociology_anthropology", "gini_coefficient", {
            "values": [0, 0, 1, 1],
        })
        extreme = self.run_tool("sociology_anthropology", "gini_coefficient", {
            "values": [0, 0, 1e308, 1e308],
        })
        self.assertAlmostEqual(base["gini_coefficient"], 0.5, places=12)
        self.assertAlmostEqual(extreme["gini_coefficient"], base["gini_coefficient"], places=12)

    def test_inventory_average_does_not_overflow_before_division(self):
        result = self.run_tool("business_management", "inventory_turnover", {
            "cost_of_goods_sold": 1e308,
            "opening_inventory": 1e308,
            "closing_inventory": 1e308,
        })
        self.assertEqual(result["average_inventory"], 1e308)
        self.assertEqual(result["inventory_turnover"], 1.0)
        self.assertEqual(result["days_inventory_outstanding"], 365.0)

    def test_weekly_training_load_monotony_and_constant_load_boundary(self):
        result = self.run_tool("health_sports_science", "weekly_training_load_summary", {
            "daily_loads": [100, 0, 100, 0, 100, 0, 100],
        })
        self.assertEqual(result["weekly_load"], 400)
        self.assertGreater(result["training_monotony"], 0)
        self.assertIsNotNone(result["training_strain"])
        constant = self.run_tool("health_sports_science", "weekly_training_load_summary", {
            "daily_loads": [50] * 7,
        })
        self.assertIsNone(constant["training_monotony"])
        self.assertIsNone(constant["training_strain"])
        self.fail_tool("health_sports_science", "weekly_training_load_summary", {
            "daily_loads": [10] * 6,
        })

    def test_timeline_interval_handles_leap_day_and_reversed_dates(self):
        result = self.run_tool("history", "timeline_interval_analysis", {
            "start_date": "2024-02-28", "end_date": "2024-03-01",
        })
        self.assertEqual(result["elapsed_days"], 2)
        self.assertEqual(result["inclusive_calendar_days"], 3)
        self.fail_tool("history", "timeline_interval_analysis", {
            "start_date": "2024-03-01", "end_date": "2024-02-28",
        })

    def test_irac_structure_checks_presence_without_claiming_legal_validity(self):
        result = self.run_tool("law", "irac_structure_check", {
            "issue": "Whether the stated conduct meets the supplied rule.",
            "rule": "Use the rule provided by the relevant authority.",
            "application": "Apply each element to the stated facts.",
            "conclusion": "State a qualified conclusion based on the analysis.",
        })
        self.assertTrue(result["structure_complete"])
        self.assertIn("does not identify governing law", result["limitations"])
        self.fail_tool("law", "irac_structure_check", {
            "issue": "Issue", "rule": "", "application": "Apply", "conclusion": "Conclusion",
        })


    def test_cash_conversion_cycle_reference_and_invalid_denominators(self):
        result = self.run_tool("accounting_finance", "cash_conversion_cycle", {
            "net_credit_sales": 3650, "cost_of_goods_sold": 3650,
            "average_receivables": 365, "average_inventory": 730,
            "average_payables": 365, "period_days": 365,
        })
        self.assertEqual(result["days_sales_outstanding"], 36.5)
        self.assertEqual(result["days_inventory_outstanding"], 73)
        self.assertEqual(result["days_payables_outstanding"], 36.5)
        self.assertEqual(result["cash_conversion_cycle_days"], 73)
        self.fail_tool("accounting_finance", "cash_conversion_cycle", {
            "net_credit_sales": 0, "cost_of_goods_sold": 1,
            "average_receivables": 0, "average_inventory": 0, "average_payables": 0,
        })

    def test_palette_contrast_audit_checks_each_foreground(self):
        result = self.run_tool("arts_design", "palette_contrast_audit", {
            "foregrounds": ["#000000", "#767676", "#FFFFFF"], "background": "#FFFFFF",
        })
        self.assertEqual(result["passing_aa_normal_text"], 2)
        self.assertEqual(len(result["results"]), 3)
        self.fail_tool("arts_design", "palette_contrast_audit", {
            "foregrounds": ["black"], "background": "#FFFFFF",
        })

    def test_inventory_turnover_reference_and_zero_average_boundary(self):
        result = self.run_tool("business_management", "inventory_turnover", {
            "cost_of_goods_sold": 1200, "opening_inventory": 100, "closing_inventory": 300,
        })
        self.assertEqual(result["average_inventory"], 200)
        self.assertEqual(result["inventory_turnover"], 6)
        self.assertAlmostEqual(result["days_inventory_outstanding"], 365 / 6)
        self.fail_tool("business_management", "inventory_turnover", {
            "cost_of_goods_sold": 100, "opening_inventory": 0, "closing_inventory": 0,
        })

    def test_thermal_expansion_reference_and_contraction(self):
        result = self.run_tool("engineering", "thermal_expansion", {
            "original_length_m": 10, "linear_expansion_per_c": 0.000012,
            "temperature_change_c": 50,
        })
        self.assertAlmostEqual(result["length_change_mm"], 6)
        self.assertAlmostEqual(result["final_length_m"], 10.006)
        contraction = self.run_tool("engineering", "thermal_expansion", {
            "original_length_m": 1, "linear_expansion_per_c": 0.01,
            "temperature_change_c": -20,
        })
        self.assertAlmostEqual(contraction["final_length_m"], 0.8)
        self.fail_tool("engineering", "thermal_expansion", {
            "original_length_m": 1, "linear_expansion_per_c": 0.1,
            "temperature_change_c": -20,
        })

    def test_thermal_expansion_rejects_overflow_in_millimetre_output(self):
        self.fail_tool("engineering", "thermal_expansion", {
            "original_length_m": 1e308,
            "linear_expansion_per_c": 1e-2,
            "temperature_change_c": 1,
        })

    def test_propositional_argument_validity_returns_counterexample(self):
        valid = self.run_tool("philosophy_ethics", "propositional_argument_validity", {
            "premises": ["A -> B", "A"], "conclusion": "B",
        })
        self.assertTrue(valid["valid"])
        invalid = self.run_tool("philosophy_ethics", "propositional_argument_validity", {
            "premises": ["A -> B"], "conclusion": "A",
        })
        self.assertFalse(invalid["valid"])
        self.assertEqual(invalid["counterexamples"], [
            {"A": False, "B": False, "premises": [True], "conclusion": False},
            {"A": False, "B": True, "premises": [True], "conclusion": False},
        ])

    def test_voter_turnout_counts_and_inconsistent_boundaries(self):
        result = self.run_tool("political_science", "voter_turnout", {
            "eligible_voters": 1000, "ballots_cast": 800, "invalid_ballots": 20,
        })
        self.assertEqual(result["turnout_percent"], 80)
        self.assertEqual(result["valid_ballots"], 780)
        self.assertEqual(result["valid_ballot_percent_of_cast"], 97.5)
        self.fail_tool("political_science", "voter_turnout", {
            "eligible_voters": 100, "ballots_cast": 101,
        })



    def test_break_even_rejects_overflowing_revenue_output(self):
        response = self.fail_tool("business_management", "break_even_analysis", {
            "fixed_cost": 1e308,
            "price_per_unit": 1e308,
            "variable_cost_per_unit": 5e307,
        })
        self.assertEqual(response["result"]["error"], "derived_result_not_finite")

    def test_financial_ratios_preserve_negative_gross_margin(self):
        result = self.run_tool("accounting_finance", "financial_ratios", {
            "current_assets": 120, "current_liabilities": 100,
            "total_liabilities": 150, "total_equity": 200,
            "revenue": 100, "cost_of_goods_sold": 130,
            "operating_income": -40, "net_income": -50,
        })
        self.assertTrue(result["ok"], result)
        self.assertAlmostEqual(result["ratios"]["gross_margin"], -0.30)
        self.assertAlmostEqual(result["ratios"]["operating_margin"], -0.40)
        self.assertAlmostEqual(result["ratios"]["net_margin"], -0.50)

    def test_z_score_standardization_reference_and_constant_boundary(self):
        result = self.run_tool("psychology", "z_score_standardization", {
            "values": [1, 2, 3],
        })
        self.assertEqual(result["mean"], 2)
        self.assertAlmostEqual(result["population_standard_deviation"], (2 / 3) ** 0.5)
        self.assertAlmostEqual(result["z_scores"][0], -1.22474487139)
        self.fail_tool("psychology", "z_score_standardization", {"values": [4, 4]})

    def test_gini_coefficient_reference_and_zero_total_boundary(self):
        result = self.run_tool("sociology_anthropology", "gini_coefficient", {
            "values": [0, 0, 10, 10],
        })
        self.assertAlmostEqual(result["gini_coefficient"], 0.5)
        equal = self.run_tool("sociology_anthropology", "gini_coefficient", {
            "values": [5, 5, 5, 5],
        })
        self.assertEqual(equal["gini_coefficient"], 0)
        self.fail_tool("sociology_anthropology", "gini_coefficient", {"values": [0, 0]})


    def test_z_score_handles_extreme_finite_values_without_zeroing_scores(self):
        result = self.run_tool("psychology", "z_score_standardization",
                               {"values": [1e308, -1e308]})
        scores = result["z_scores"]
        self.assertTrue(all(math.isfinite(value) for value in scores), result)
        self.assertAlmostEqual(scores[0], 1.0, places=12)
        self.assertAlmostEqual(scores[1], -1.0, places=12)
        self.assertEqual(result["mean"], 0.0)
        self.assertAlmostEqual(result["population_standard_deviation"], 1e308, places=12)

    def test_z_score_is_invariant_under_positive_scaling(self):
        base = [1.0, 2.0, 4.0, 8.0, 16.0]
        original = self.run_tool("psychology", "z_score_standardization", {"values": base})
        scaled = self.run_tool("psychology", "z_score_standardization",
                               {"values": [value * 1e150 for value in base]})
        for actual, expected in zip(scaled["z_scores"], original["z_scores"]):
            self.assertAlmostEqual(actual, expected, places=11)

    def test_cronbach_alpha_is_stable_under_large_global_scaling(self):
        base = [[1, 1], [2, 3], [3, 2], [4, 5], [5, 4], [6, 7]]
        original = self.run_tool("psychology", "cronbach_alpha", {"responses": base})
        scaled = self.run_tool("psychology", "cronbach_alpha",
                               {"responses": [[value * 1e150 for value in row] for row in base]})
        self.assertAlmostEqual(scaled["cronbach_alpha"], original["cronbach_alpha"], places=10)
        self.assertTrue(math.isfinite(scaled["total_score_variance"]))
        self.assertTrue(all(math.isfinite(value) for value in scaled["item_variances"]))



if __name__ == "__main__":
    unittest.main()
