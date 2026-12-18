"""Biology DNA sequence adapter correctness and metamorphic tests."""
import unittest
from unittest.mock import patch

from src.engines.biology_engine import BiologyEngine


class BiologyEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = BiologyEngine()

    def analyse(self, sequence):
        response = self.engine.execute("dna_sequence_analysis", {"sequence": sequence})
        self.assertTrue(response["ok"], response)
        self.assertTrue(response["result"]["ok"], response)
        return response["result"]

    def test_no_hardcoded_curriculum_or_seed_knowledge(self):
        coverage = self.engine.coverage()
        self.assertEqual(coverage["approved_passages"], 0)
        self.assertEqual(coverage["pending_passages"], 0)
        self.assertIn("dna_sequence_analysis", {
            item["capability_id"] for item in self.engine.capability_manifest()
        })

    def test_gc_fraction_excludes_ambiguous_n_bases(self):
        result = self.analyse("ACGTNN")
        self.assertEqual(result["length_bases"], 6)
        self.assertEqual(result["known_bases"], 4)
        self.assertEqual(result["ambiguous_bases"], 2)
        self.assertAlmostEqual(result["gc_percent_of_known_bases"], 50.0)

    def test_reverse_complement_is_an_involution(self):
        sequences = ("ACGT", "AACCGGTT", "ACGTNACGTTN", "TTTCCCGGAAA")
        for sequence in sequences:
            with self.subTest(sequence=sequence):
                once = self.analyse(sequence)["reverse_complement"]
                twice = self.analyse(once)["reverse_complement"]
                self.assertEqual(twice, sequence)

    def test_complement_and_reverse_complement_have_equal_length(self):
        for sequence in ("A", "ACGT", "NNNN", "ACGTTGCA"):
            with self.subTest(sequence=sequence):
                result = self.analyse(sequence)
                self.assertEqual(len(result["complement"]), len(sequence))
                self.assertEqual(len(result["reverse_complement"]), len(sequence))

    def test_dna_and_equivalent_rna_input_normalize_consistently(self):
        dna = self.analyse("ACGTT")
        rna = self.analyse("ACGUU")
        self.assertEqual(dna["base_counts"], rna["base_counts"])
        self.assertEqual(dna["reverse_complement"], rna["reverse_complement"])
        self.assertEqual(dna["rna_transcript"], rna["rna_transcript"])

    def test_whitespace_and_case_do_not_change_sequence_result(self):
        plain = self.analyse("ACGTN")
        formatted = self.analyse(" acg\nt n ".replace(" ", ""))
        self.assertEqual(plain["base_counts"], formatted["base_counts"])
        self.assertEqual(plain["gc_percent_of_known_bases"],
                         formatted["gc_percent_of_known_bases"])

    def test_rejects_unicode_that_uppercases_into_valid_iupac_letters(self):
        # Unicode long-s uppercases to S, while sharp-s uppercases to SS.
        # Neither is a valid ASCII nucleotide symbol in raw input.
        for sequence in ("AſC", "AßC", "AKC"):
            with self.subTest(sequence=sequence):
                response = self.engine.execute("dna_sequence_analysis", {"sequence": sequence})
                self.assertFalse(response["ok"], response)
                self.assertEqual(response["result"]["error"], "sequence_contains_invalid_bases")

    def test_rejects_oversized_raw_input_before_normalizing_whitespace(self):
        response = self.engine.execute("dna_sequence_analysis", {"sequence": " " * 4_000_001})
        self.assertFalse(response["ok"], response)
        self.assertEqual(response["result"]["error"], "sequence_input_too_large")

    def test_rejects_non_text_empty_oversized_and_invalid_alphabet(self):
        for sequence in (None, 123, True, {}, "", "ACGTZ", "ACGT-ACGT"):
            with self.subTest(sequence=sequence):
                response = self.engine.execute("dna_sequence_analysis", {"sequence": sequence})
                self.assertFalse(response["ok"], response)
                self.assertFalse(response["result"]["ok"], response)
        oversized = self.engine.execute("dna_sequence_analysis", {
            "sequence": "A" * 2_000_001,
        })
        self.assertFalse(oversized["ok"], oversized)
        self.assertFalse(oversized["result"]["ok"], oversized)
        self.assertEqual(oversized["result"]["error"], "sequence_too_long")


    def test_full_iupac_dna_alphabet_is_supported_and_complement_is_involution(self):
        sequence = "ACGTRYSWKMBDHVN"
        result = self.analyse(sequence)
        self.assertEqual(result["length_bases"], len(sequence))
        self.assertEqual(result["known_bases"], 4)
        self.assertEqual(result["ambiguous_bases"], 11)
        once = result["reverse_complement"]
        self.assertEqual(self.analyse(once)["reverse_complement"], sequence)

    def test_iupac_ambiguity_codes_are_excluded_from_gc_denominator(self):
        result = self.analyse("GCRYSWKMBDHVN")
        self.assertEqual(result["known_bases"], 2)
        self.assertEqual(result["ambiguous_bases"], 11)
        self.assertAlmostEqual(result["gc_percent_of_known_bases"], 100.0)


    def test_iupac_complement_fallback_matches_biopython_semantics(self):
        import builtins

        sequence = "ACGTRYSWKMBDHVN"
        original_import = builtins.__import__

        def without_biopython(name, *args, **kwargs):
            if name == "Bio" or name.startswith("Bio."):
                raise ImportError("Biopython intentionally disabled for fallback test")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_biopython):
            response = self.engine.execute("dna_sequence_analysis", {"sequence": sequence})
        self.assertTrue(response["ok"], response)
        result = response["result"]
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["complement"], "TGCAYRSWMKVHDBN")
        self.assertEqual(result["reverse_complement"], "NBDHVKMWSRYACGT")
        self.assertEqual(result["known_bases"], 4)
        self.assertEqual(result["ambiguous_bases"], 11)
        self.assertAlmostEqual(result["gc_percent_of_known_bases"], 50.0)

    def test_all_iupac_ambiguous_bases_have_undefined_gc_fraction(self):
        result = self.analyse("RYSWKMBDHVN")
        self.assertIsNone(result["gc_percent_of_known_bases"])
        self.assertEqual(result["known_bases"], 0)
        self.assertEqual(result["ambiguous_bases"], 11)

    def test_all_ambiguous_sequence_has_undefined_gc_fraction(self):
        result = self.analyse("NNNN")
        self.assertIsNone(result["gc_percent_of_known_bases"])
        self.assertEqual(result["known_bases"], 0)


if __name__ == "__main__":
    unittest.main()
