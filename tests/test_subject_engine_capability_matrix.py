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
            ("ict", "base_conversion",
             {"value": "101101", "source_base": 2, "target_base": 10}),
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
            ("statistics", "pearson_correlation",
             {"x": [1, 2, 3, 4], "y": [2, 4, 6, 8]}),
            ("statistics", "probability_distribution",
             {"distribution": "binom", "parameters": {"n": 10, "p": 0.5},
              "operation": "pmf", "x": 5}),
            ("statistics", "hypothesis_test",
             {"test": "one_sample_t", "values": [2, 3, 4, 5, 6],
              "population_mean": 0}),
        ]
        for subject, capability, payload in cases:
            with self.subTest(subject=subject, capability=capability):
                self.execute(subject, capability, payload)

    def test_source_only_subjects_fail_closed_for_unimplemented_domain_tools(self):
        source_only = {
            "accounting_finance", "arts_design", "business_management",
            "engineering", "health_sports_science", "history", "law",
            "philosophy_ethics", "political_science", "psychology",
            "sociology_anthropology",
        }
        self.assertEqual(len(source_only), 11)
        for subject in sorted(source_only):
            with self.subTest(subject=subject):
                response = self.core.route(subject, "unimplemented_domain_calculation", {})
                self.assertFalse(response.get("ok"))
                self.assertEqual(response.get("status"), "build_required")
                proposal = response.get("proposal", {})
                self.assertEqual(proposal.get("status"), "approval_required")
                self.assertTrue(proposal.get("required_evidence"))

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
