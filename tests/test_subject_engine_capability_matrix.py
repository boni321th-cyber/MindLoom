"""Cross-subject execution matrix for implemented deterministic capabilities.

Inputs are ephemeral test fixtures only; this file does not seed curriculum,
student records, or source knowledge.
"""
import unittest

from src.engines.global_core import GlobalCore


class SubjectEngineCapabilityMatrixTests(unittest.TestCase):
    def setUp(self):
        self.core = GlobalCore()

    def execute(self, subject, capability, payload):
        response = self.core.route(subject, capability, payload)
        self.assertTrue(response.get("ok"), (subject, capability, response))
        self.assertEqual(response.get("subject"), subject)
        self.assertEqual(response.get("status"), "executed")
        result = response.get("result")
        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("ok"), (subject, capability, result))
        return result

    def test_all_deterministic_subject_capabilities_execute(self):
        cases = [
            ("astronomy", "kepler_orbital_period",
             {"semi_major_axis_au": 1, "central_mass_solar": 1}),
            ("bangla", "text_profile", {"text": "বাংলা ভাষা সুন্দর।"}),
            ("biology", "dna_sequence_analysis", {"sequence": "ACGTN"}),
            ("chemistry", "reaction_balance",
             {"reactants": ["H2", "O2"], "products": ["H2O"]}),
            ("computer_science", "python_static_analysis",
             {"code": "def add(a, b):\n    return a + b\n"}),
            ("economics", "market_equilibrium",
             {"demand_intercept": 100, "demand_slope": 2,
              "supply_intercept": 10, "supply_slope": 1}),
            ("economics", "price_elasticity",
             {"quantity_initial": 100, "quantity_final": 80,
              "price_initial": 10, "price_final": 12}),
            ("electronics", "ohms_law",
             {"voltage_v": 12, "current_a": 2, "resistance_ohm": None}),
            ("english", "text_profile",
             {"text": "Clear explanations help learners understand ideas."}),
            ("geography", "great_circle_distance",
             {"lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1}),
            ("geography", "spherical_polygon_area",
             {"coordinates": [[0, 0], [0, 1], [1, 1], [1, 0]]}),
            ("geography", "ellipsoidal_geodesic_distance",
             {"lat1": -41.32, "lon1": 174.81, "lat2": 40.96, "lon2": -5.50}),
            ("geography", "ellipsoidal_polygon_area",
             {"coordinates": [[0, 0], [0, 1], [1, 1], [1, 0]]}),
            ("ict", "base_conversion", {"value": "101101", "source_base": 2, "target_base": 10}),
            ("ict", "truth_table", {"operator": "XOR"}),
            ("ict", "boolean_expression_truth_table", {"expression": "A AND NOT B"}),
            ("mathematics", "linear_equation", {"equation": "x^2 - 4 = 0"}),
            ("music", "midi_pitch_frequency", {"midi_note": 69}),
            ("physics", "projectile_motion", {"speed_m_s": 20, "angle_deg": 45}),
            ("physics", "linear_kinematics",
             {"initial_velocity_m_s": 2, "acceleration_m_s2": 3, "time_s": 4}),
            ("physics", "work_and_energy",
             {"force_n": 10, "displacement_m": 5, "mass_kg": 2, "speed_m_s": 3}),
            ("statistics", "descriptive_statistics", {"values": [1, 2, 3, 4, 5]}),
            ("statistics", "frequency_table", {"values": [1, 1, 2, 3]}),
            ("statistics", "pearson_correlation", {"x": [1, 2, 3, 4], "y": [2, 4, 6, 8]}),
            ("statistics", "probability_distribution",
             {"distribution": "binom", "parameters": {"n": 10, "p": 0.5},
              "operation": "pmf", "x": 5}),
            ("statistics", "hypothesis_test",
             {"test": "one_sample_t", "values": [2, 3, 4, 5, 6], "population_mean": 0}),
            ("accounting_finance", "financial_ratios",
             {"current_assets": 200, "current_liabilities": 100, "total_liabilities": 300,
              "total_equity": 150, "revenue": 1000, "cost_of_goods_sold": 600,
              "operating_income": 100, "net_income": 80}),
            ("arts_design", "color_contrast", {"foreground": "#000000", "background": "#FFFFFF"}),
            ("business_management", "break_even_analysis",
             {"fixed_cost": 1000, "price_per_unit": 25, "variable_cost_per_unit": 15}),
            ("business_management", "unit_economics",
             {"acquisition_spend": 1000, "new_customers": 100,
              "monthly_revenue_per_customer": 20, "monthly_variable_cost_per_customer": 8,
              "monthly_customer_churn_rate": 0.1}),
            ("engineering", "axial_member_analysis",
             {"axial_force_n": 10000, "cross_section_area_mm2": 100, "length_mm": 1000,
              "youngs_modulus_gpa": 200, "yield_strength_mpa": 250}),
            ("health_sports_science", "session_training_load",
             {"sessions": [{"duration_minutes": 60, "session_rpe": 5}]}),
            ("history", "chronology_audit",
             {"events": [{"label": "Temporary event", "date": "2020-01-01",
                          "source": "Temporary test locator"}]}),
            ("law", "legal_citation_completeness",
             {"jurisdiction": "Example", "court": "Example Court", "year": "2020",
              "case_name": "A v B", "neutral_citation": "2020 EX 1"}),
            ("philosophy_ethics", "argument_structure",
             {"premises": ["P1"], "conclusion": "C", "inferential_link": "P1 supports C"}),
            ("political_science", "dhondt_seat_allocation",
             {"parties": [{"name": "A", "votes": 100}, {"name": "B", "votes": 80}], "seats": 3}),
            ("psychology", "likert_scale_score",
             {"items": [{"label": "Temporary item", "response": 4}]}),
            ("sociology_anthropology", "categorical_crosstab",
             {"row_field": "group", "column_field": "choice",
              "records": [{"group": "A", "choice": "yes"}, {"group": "B", "choice": "no"}]}),
            ("accounting_finance", "straight_line_depreciation",
             {"asset_cost": 10000, "salvage_value": 1000, "useful_life_years": 3}),
            ("arts_design", "hsl_color_harmony", {"color": "#FF0000"}),
            ("business_management", "discounted_cash_flow",
             {"initial_investment": 100, "cash_flows": [60, 60], "discount_rate": 0.1}),
            ("engineering", "simply_supported_beam_center_load",
             {"point_load_n": 1000, "span_m": 2, "youngs_modulus_gpa": 200,
              "second_moment_mm4": 1000000}),
            ("philosophy_ethics", "propositional_truth_table",
             {"expression": "(A AND B) -> A"}),
            ("political_science", "largest_remainder_allocation",
             {"parties": [{"name": "A", "votes": 100}, {"name": "B", "votes": 80},
                          {"name": "C", "votes": 30}], "seats": 5}),
            ("psychology", "cronbach_alpha", {"responses": [[1, 1], [2, 2], [3, 3], [4, 4]]}),
            ("sociology_anthropology", "shannon_diversity", {"counts": {"A": 1, "B": 1}}),
            ("health_sports_science", "weekly_training_load_summary",
             {"daily_loads": [100, 0, 100, 0, 100, 0, 100]}),
            ("history", "timeline_interval_analysis",
             {"start_date": "2024-02-28", "end_date": "2024-03-01"}),
            ("law", "irac_structure_check",
             {"issue": "Issue", "rule": "Rule", "application": "Application",
              "conclusion": "Conclusion"}),
            ("accounting_finance", "cash_conversion_cycle", {
                "net_credit_sales": 3650, "cost_of_goods_sold": 3650,
                "average_receivables": 365, "average_inventory": 730,
                "average_payables": 365}),
            ("arts_design", "palette_contrast_audit", {
                "foregrounds": ["#000000", "#767676"], "background": "#FFFFFF"}),
            ("business_management", "inventory_turnover", {
                "cost_of_goods_sold": 1200, "opening_inventory": 100, "closing_inventory": 300}),
            ("engineering", "thermal_expansion", {
                "original_length_m": 10, "linear_expansion_per_c": 0.000012,
                "temperature_change_c": 50}),
            ("philosophy_ethics", "propositional_argument_validity", {
                "premises": ["A -> B", "A"], "conclusion": "B"}),
            ("political_science", "voter_turnout", {
                "eligible_voters": 1000, "ballots_cast": 800, "invalid_ballots": 20}),
            ("psychology", "z_score_standardization", {"values": [1, 2, 3]}),
            ("sociology_anthropology", "gini_coefficient", {"values": [0, 0, 10, 10]}),
        ]
        self.assertEqual(len(cases), 57)
        for subject, capability, payload in cases:
            with self.subTest(subject=subject, capability=capability):
                self.execute(subject, capability, payload)

    def test_all_eleven_previously_source_only_engines_execute_real_tools(self):
        cases = [
            ("accounting_finance", "financial_ratios", {
                "current_assets": 200, "current_liabilities": 100,
                "total_liabilities": 300, "total_equity": 150,
                "revenue": 1000, "cost_of_goods_sold": 600,
                "operating_income": 100, "net_income": 80}),
            ("arts_design", "color_contrast", {"foreground": "#000000", "background": "#FFFFFF"}),
            ("business_management", "break_even_analysis", {
                "fixed_cost": 1000, "price_per_unit": 25, "variable_cost_per_unit": 15}),
            ("business_management", "unit_economics", {
                "acquisition_spend": 1000, "new_customers": 100,
                "monthly_revenue_per_customer": 20, "monthly_variable_cost_per_customer": 8,
                "monthly_customer_churn_rate": 0.1}),
            ("engineering", "axial_member_analysis", {
                "axial_force_n": 10000, "cross_section_area_mm2": 100, "length_mm": 1000,
                "youngs_modulus_gpa": 200, "yield_strength_mpa": 250}),
            ("health_sports_science", "session_training_load", {
                "sessions": [{"duration_minutes": 60, "session_rpe": 5}]}),
            ("history", "chronology_audit", {"events": [
                {"label": "Temporary event", "date": "2020-01-01", "source": "Test locator"}]}),
            ("law", "legal_citation_completeness", {
                "jurisdiction": "Example", "court": "Example Court", "year": "2020",
                "case_name": "A v B", "neutral_citation": "2020 EX 1"}),
            ("philosophy_ethics", "argument_structure", {
                "premises": ["P1"], "conclusion": "C", "inferential_link": "P1 supports C"}),
            ("political_science", "dhondt_seat_allocation", {
                "parties": [{"name": "A", "votes": 100}, {"name": "B", "votes": 80}],
                "seats": 3}),
            ("psychology", "likert_scale_score", {
                "items": [{"label": "Temporary item", "response": 4}]}),
            ("sociology_anthropology", "categorical_crosstab", {
                "row_field": "group", "column_field": "choice",
                "records": [{"group": "A", "choice": "yes"}, {"group": "B", "choice": "no"}]}),
        ]
        for subject, capability, payload in cases:
            with self.subTest(subject=subject, capability=capability):
                self.execute(subject, capability, payload)

    def test_unknown_subject_capability_is_never_silently_executed(self):
        response = self.core.route("mathematics", "invented_capability", {})
        self.assertFalse(response.get("ok"))
        self.assertEqual(response.get("status"), "build_required")

    def test_capability_execution_is_lazy_and_repeatable(self):
        first = self.core.route("astronomy", "kepler_orbital_period",
                                {"semi_major_axis_au": 1, "central_mass_solar": 1})
        second = self.core.route("astronomy", "kepler_orbital_period",
                                 {"semi_major_axis_au": 1, "central_mass_solar": 1})
        self.assertAlmostEqual(
            first["result"]["orbital_period_seconds"],
            second["result"]["orbital_period_seconds"],
            places=9,
        )
        self.assertEqual(self.core.health()["instantiated_subjects"], ["astronomy"])


if __name__ == "__main__":
    unittest.main()
