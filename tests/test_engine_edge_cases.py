"""Regression tests for strict input typing and physical/domain invariants."""
import unittest
from unittest.mock import patch

from src.engines.biology_engine import BiologyEngine
from src.engines.electronics_engine import ElectronicsEngine
from src.engines.music_engine import MusicEngine


class EngineEdgeCaseRegressionTests(unittest.TestCase):
    def test_biology_rejects_non_text_sequence_instead_of_stringifying(self):
        engine = BiologyEngine()
        for value in (12345, ["A", "C", "G", "T"], {"sequence": "ACGT"}, None, True):
            with self.subTest(value=value):
                result = engine.execute("dna_sequence_analysis", {"sequence": value})
                self.assertFalse(result["result"]["ok"])
                self.assertEqual(result["result"]["error"], "sequence_must_be_text")

    def test_biology_normalizes_whitespace_and_rna_but_counts_ambiguity(self):
        engine = BiologyEngine()
        result = engine.execute("dna_sequence_analysis", {"sequence": " ac gu\nN "})["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(result["length_bases"], 5)
        self.assertEqual({base: result["base_counts"][base] for base in "ACGTN"},
                         {"A": 1, "C": 1, "G": 1, "T": 1, "N": 1})
        self.assertEqual(sum(result["base_counts"].values()), result["length_bases"])
        self.assertAlmostEqual(result["gc_percent_of_known_bases"], 50.0)
        self.assertEqual(result["rna_transcript"], "ACGUN")

    def test_biology_uses_biopython_for_sequence_operations(self):
        import Bio
        engine = BiologyEngine()
        result = engine.execute(
            "dna_sequence_analysis", {"sequence": "acguN"}
        )["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(result["tool"], "Biopython")
        self.assertEqual(result["tool_version"], Bio.__version__)
        self.assertEqual(result["complement"], "TGCAN")
        self.assertEqual(result["reverse_complement"], "NACGT")
        self.assertEqual(result["rna_transcript"], "ACGUN")
        self.assertAlmostEqual(result["gc_percent_of_known_bases"], 50.0)

    def test_biology_returns_no_gc_percentage_for_all_ambiguous_sequence(self):
        result = BiologyEngine().execute(
            "dna_sequence_analysis", {"sequence": "NNNN"}
        )["result"]
        self.assertTrue(result["ok"])
        self.assertIsNone(result["gc_percent_of_known_bases"])
        self.assertEqual(result["ambiguous_bases"], 4)

    def test_biology_uses_bounded_standard_library_fallback_without_biopython(self):
        import builtins
        original_import = builtins.__import__

        def import_without_biopython(name, *args, **kwargs):
            if name == "Bio" or name.startswith("Bio."):
                raise ImportError("Biopython intentionally hidden in this test")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=import_without_biopython):
            result = BiologyEngine().execute(
                "dna_sequence_analysis", {"sequence": "ACGTN"}
            )["result"]

        self.assertTrue(result["ok"])
        self.assertEqual(result["tool"], "Python standard-library fallback")
        self.assertEqual(result["reverse_complement"], "NACGT")
        self.assertAlmostEqual(result["gc_percent_of_known_bases"], 50.0)

    def test_music_rejects_fractional_midi_note_instead_of_truncating(self):
        engine = MusicEngine()
        for note in (69.5, "69.5", -0.1, 127.1, True, float("nan"), float("inf")):
            with self.subTest(note=note):
                result = engine.execute("midi_pitch_frequency", {"midi_note": note})["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(
                    result["error"],
                    "midi_note_must_be_an_integer_0_to_127_and_tuning_positive",
                )

    def test_music_accepts_integer_valued_note_and_nonstandard_tuning(self):
        engine = MusicEngine()
        result = engine.execute("midi_pitch_frequency", {
            "midi_note": 69.0, "concert_a_hz": 442.0,
        })["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(result["midi_note"], 69)
        self.assertAlmostEqual(result["frequency_hz"], 442.0)

    def test_electronics_rejects_nonpositive_derived_resistance(self):
        engine = ElectronicsEngine()
        for voltage, current in ((0, 2), (12, -2), (-12, 2)):
            with self.subTest(voltage=voltage, current=current):
                result = engine.execute("ohms_law", {
                    "voltage_v": voltage, "current_a": current,
                    "resistance_ohm": None,
                })["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(
                    result["error"],
                    "provide_exactly_two_finite_values_and_positive_resistance",
                )

    def test_electronics_rejects_integer_values_outside_float_range(self):
        engine = ElectronicsEngine()
        result = engine.execute("ohms_law", {
            "voltage_v": 10 ** 10000, "current_a": 2, "resistance_ohm": None,
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(
            result["error"],
            "provide_exactly_two_finite_values_and_positive_resistance",
        )

    def test_electronics_accepts_positive_derived_resistance(self):
        engine = ElectronicsEngine()
        result = engine.execute("ohms_law", {
            "voltage_v": 12, "current_a": 2, "resistance_ohm": None,
        })["result"]
        self.assertTrue(result["ok"])
        self.assertEqual(result["resistance_ohm"], 6.0)

    def test_astronomy_rejects_coerced_numeric_strings_and_non_numbers(self):
        from src.engines.astronomy_engine import AstronomyEngine

        engine = AstronomyEngine()
        for axis, value in (
            ("semi_major_axis_au", "1"),
            ("central_mass_solar", "1"),
            ("semi_major_axis_au", True),
            ("central_mass_solar", None),
            ("semi_major_axis_au", [1]),
        ):
            payload = {"semi_major_axis_au": 1, "central_mass_solar": 1}
            payload[axis] = value
            with self.subTest(axis=axis, value=value):
                result = engine.execute("kepler_orbital_period", payload)["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], "invalid_semi_major_axis_or_central_mass")

    def test_astronomy_accepts_representable_period_despite_intermediate_underflow(self):
        from src.engines.astronomy_engine import AstronomyEngine
        result = AstronomyEngine().execute("kepler_orbital_period", {
            "semi_major_axis_au": 1e-200, "central_mass_solar": 1.0,
        })["result"]
        self.assertTrue(result["ok"], result)
        self.assertGreater(result["orbital_period_seconds"], 0)
        self.assertGreater(result["orbital_period_days"], 0)
        self.assertGreater(result["orbital_period_years"], 0)

    def test_astronomy_rejects_period_below_float_range(self):
        from src.engines.astronomy_engine import AstronomyEngine
        result = AstronomyEngine().execute("kepler_orbital_period", {
            "semi_major_axis_au": 1e-225, "central_mass_solar": 1.0,
        })["result"]
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "invalid_semi_major_axis_or_central_mass")

    def test_astronomy_kepler_period_matches_solar_earth_reference(self):
        from src.engines.astronomy_engine import AstronomyEngine

        result = AstronomyEngine().execute(
            "kepler_orbital_period",
            {"semi_major_axis_au": 1.0, "central_mass_solar": 1.0},
        )["result"]
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["orbital_period_days"], 365.2569, delta=0.01)

    def test_electronics_rejects_coerced_numeric_strings_and_non_numbers(self):
        engine = ElectronicsEngine()
        for field, value in (
            ("voltage_v", "12"),
            ("current_a", "2"),
            ("voltage_v", True),
            ("current_a", [2]),
        ):
            payload = {"voltage_v": 12, "current_a": 2, "resistance_ohm": None}
            payload[field] = value
            with self.subTest(field=field, value=value):
                result = engine.execute("ohms_law", payload)["result"]
                self.assertFalse(result["ok"])
                self.assertEqual(
                    result["error"],
                    "provide_exactly_two_finite_values_and_positive_resistance",
                )


if __name__ == "__main__":
    unittest.main()
