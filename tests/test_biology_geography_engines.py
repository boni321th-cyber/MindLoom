import unittest
from src.engines.biology_engine import BiologyEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.engine_registry import build_default_registry
from src.engines.execution_orchestrator import ExecutionOrchestrator
from src.engines.output_validator import EngineOutputValidator


class BiologyEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = BiologyEngine()

    def test_heterozygous_monohybrid_cross(self):
        result = self.engine.execute("Solve the monohybrid cross Aa x Aa")
        self.assertTrue(result["ok"])
        data = result["result"]
        self.assertEqual(data["genotype_counts"], {"AA": 1, "Aa": 2, "aa": 1})
        self.assertEqual(data["phenotype_counts_under_complete_dominance"],
                         {"dominant": 3, "recessive": 1})

    def test_homozygous_dominant_cross(self):
        result = self.engine.execute("AA x aa")
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["genotype_counts"], {"Aa": 4})

    def test_homozygous_recessive_cross(self):
        result = self.engine.execute("aa x aa")
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["genotype_counts"], {"aa": 4})

    def test_dihybrid_cross_produces_sixteen_outcomes(self):
        result = self.engine.execute("Solve AaBb x AaBb")
        self.assertTrue(result["ok"])
        data = result["result"]
        self.assertEqual(data["cross_type"], "dihybrid")
        self.assertEqual(data["outcome_count"], 16)
        self.assertEqual(sum(data["genotype_counts"].values()), 16)
        self.assertEqual(data["phenotype_counts_under_complete_dominance"],
                         {"dominantdominant": 9, "dominantrecessive": 3,
                          "recessivedominant": 3, "recessiverecessive": 1})
        self.assertIn("independent assortment", data["assumption"].lower())

    def test_dihybrid_cross_requires_matching_loci(self):
        self.assertFalse(self.engine.execute("AaBb x AaCc")["ok"])

    def test_dihybrid_output_is_independently_verified(self):
        result = self.engine.execute("AaBb x AaBb")
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "ready_with_checks")

    def test_tampered_dihybrid_phenotype_ratio_is_blocked(self):
        result = self.engine.execute("AaBb x AaBb")
        result["result"]["phenotype_counts_under_complete_dominance"]["dominantdominant"] = 16
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_hardy_weinberg_from_recessive_allele_frequency(self):
        result = self.engine.execute("Hardy-Weinberg q=0.2")
        self.assertTrue(result["ok"])
        data = result["result"]
        self.assertAlmostEqual(data["p"], 0.8)
        self.assertAlmostEqual(data["carrier_frequency"], 0.32)
        self.assertAlmostEqual(sum(data["genotype_frequencies"].values()), 1.0)

    def test_hardy_weinberg_from_recessive_phenotype_frequency(self):
        result = self.engine.execute("Hardy-Weinberg recessive phenotype frequency=0.04")
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["q"], 0.2)
        self.assertAlmostEqual(result["result"]["carrier_frequency"], 0.32)

    def test_hardy_weinberg_requires_explicit_frequency(self):
        self.assertFalse(self.engine.execute("Explain Hardy-Weinberg equilibrium")["ok"])

    def test_hardy_weinberg_output_is_independently_verified(self):
        result = self.engine.execute("Hardy-Weinberg q=0.2")
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "ready_with_checks")

    def test_tampered_hardy_weinberg_frequency_is_blocked(self):
        result = self.engine.execute("Hardy-Weinberg q=0.2")
        result["result"]["carrier_frequency"] = 0.99
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_michaelis_menten_rate(self):
        result = self.engine.execute("Michaelis-Menten Vmax=100 Km=5 [S]=10")
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["initial_rate"], 100*10/15)

    def test_michaelis_menten_requires_all_labelled_inputs(self):
        self.assertFalse(self.engine.execute("Michaelis-Menten Vmax=100 Km=5")["ok"])

    def test_michaelis_menten_output_is_independently_verified(self):
        result = self.engine.execute("Michaelis-Menten Vmax=100 Km=5 [S]=10")
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "ready_with_checks")

    def test_tampered_enzyme_rate_is_blocked(self):
        result = self.engine.execute("Michaelis-Menten Vmax=100 Km=5 [S]=10")
        result["result"]["initial_rate"] = 100
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_cell_surface_area_to_volume_for_spherical_cell(self):
        result = self.engine.execute("Calculate cell surface area to volume ratio radius=2 um")
        self.assertTrue(result["ok"])
        data = result["result"]
        self.assertAlmostEqual(data["surface_area_to_volume_per_m"], 3/(2e-6))
        self.assertEqual(data["geometry"], "sphere")

    def test_cell_geometry_requires_explicit_radius(self):
        self.assertFalse(self.engine.execute("Calculate cell surface area to volume ratio")["ok"])

    def test_cell_geometry_is_independently_verified(self):
        result = self.engine.execute("Cell surface area to volume radius=2 um")
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "ready_with_checks")

    def test_tampered_cell_volume_is_blocked(self):
        result = self.engine.execute("Cell surface area to volume radius=2 um")
        result["result"]["volume_m3"] = 1
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_fick_membrane_diffusion_rate(self):
        result = self.engine.execute("Fick diffusion D=1e-9 area=0.01 delta C=2 thickness=1e-6")
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["diffusion_rate_mol_s"], 2e-5)

    def test_fick_diffusion_requires_all_explicit_si_inputs(self):
        self.assertFalse(self.engine.execute("Fick diffusion D=1e-9 area=0.01").get("ok"))

    def test_fick_diffusion_is_independently_verified(self):
        result = self.engine.execute("Fick diffusion D=1e-9 area=0.01 delta C=2 thickness=1e-6")
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "ready_with_checks")

    def test_tampered_fick_diffusion_rate_is_blocked(self):
        result = self.engine.execute("Fick diffusion D=1e-9 area=0.01 delta C=2 thickness=1e-6")
        result["result"]["diffusion_rate_mol_s"] = 1
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_photosynthesis_stoichiometry_limiting_reactant(self):
        result = self.engine.execute("Photosynthesis CO2=12 mol H2O=18 mol")
        self.assertTrue(result["ok"])
        data = result["result"]
        self.assertEqual(data["limiting_reactant"], "CO2")
        self.assertAlmostEqual(data["glucose_max_mol"], 2)
        self.assertAlmostEqual(data["oxygen_max_mol"], 12)

    def test_photosynthesis_requires_explicit_moles(self):
        self.assertFalse(self.engine.execute("Explain photosynthesis")["ok"])

    def test_photosynthesis_independent_validation_and_tamper_block(self):
        result = self.engine.execute("Photosynthesis CO2=12 mol H2O=18 mol")
        self.assertEqual(EngineOutputValidator().validate("biology_engine", result)["status"], "ready_with_checks")
        result["result"]["glucose_max_mol"] = 99
        self.assertEqual(EngineOutputValidator().validate("biology_engine", result)["status"], "blocked_invalid_output")

    def test_cellular_respiration_stoichiometry_and_atp_range(self):
        result = self.engine.execute("Aerobic respiration glucose=2 mol O2=18 mol")
        self.assertTrue(result["ok"])
        data = result["result"]
        self.assertAlmostEqual(data["glucose_fully_oxidized_mol"], 2)
        self.assertEqual(data["atp_estimate_mol_range"], [60, 64])
        self.assertEqual(EngineOutputValidator().validate("biology_engine", result)["status"], "ready_with_checks")

    def test_cellular_respiration_requires_explicit_inputs(self):
        self.assertFalse(self.engine.execute("Explain cellular respiration")["ok"])

    def test_respiration_tampered_atp_range_is_blocked(self):
        result = self.engine.execute("Aerobic respiration glucose=2 mol O2=18 mol")
        result["result"]["atp_estimate_mol_range"] = [1, 2]
        self.assertEqual(EngineOutputValidator().validate("biology_engine", result)["status"], "blocked_invalid_output")

    def test_osmosis_vant_hoff_pressure(self):
        result = self.engine.execute("Osmosis i=2 C=0.1 mol/L T=300 K")
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["osmotic_pressure_kPa"], 498.86775708, places=5)
        self.assertEqual(EngineOutputValidator().validate("biology_engine", result)["status"], "ready_with_checks")

    def test_osmosis_requires_explicit_inputs(self):
        self.assertFalse(self.engine.execute("Explain osmosis")["ok"])

    def test_osmosis_tampered_pressure_is_blocked(self):
        result = self.engine.execute("Osmosis i=2 C=0.1 mol/L T=300 K")
        result["result"]["osmotic_pressure_Pa"] = 10
        self.assertEqual(EngineOutputValidator().validate("biology_engine", result)["status"], "blocked_invalid_output")

    def test_incompatible_gene_loci_rejected(self):
        self.assertFalse(self.engine.execute("Aa x Bb")["ok"])

    def test_requires_explicit_parental_genotypes(self):
        self.assertFalse(self.engine.execute("Explain inheritance")["ok"])


class GeographyEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = GeographyEngine()

    def test_great_circle_distance_between_explicit_coordinates(self):
        result = self.engine.execute("Find distance between coordinates: 23.8103, 90.4125 and 22.3569, 91.7832")
        self.assertTrue(result["ok"])
        self.assertGreater(result["result"]["great_circle_distance_km"], 0)
        self.assertGreaterEqual(result["result"]["initial_bearing_degrees"], 0)
        self.assertLess(result["result"]["initial_bearing_degrees"], 360)

    def test_invalid_latitude_rejected(self):
        self.assertFalse(self.engine.execute("coordinates: 95, 10 and 20, 30")["ok"])

    def test_requires_explicit_coordinate_cue(self):
        self.assertFalse(self.engine.execute("23.8, 90.4 and 22.3, 91.7")["ok"])

    def test_identical_coordinates_have_no_bearing(self):
        result = self.engine.execute("coordinates: 23.8, 90.4 and 23.8, 90.4")
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["great_circle_distance_km"], 0)
        self.assertIsNone(result["result"]["initial_bearing_degrees"])


class BiologyGeographyIntegrationTests(unittest.TestCase):
    def test_registry_contains_new_engines(self):
        names = {item["name"] for item in build_default_registry().list_capabilities()}
        self.assertTrue({"biology_engine", "geography_engine"}.issubset(names))

    def test_biology_route_executes_and_validates(self):
        result = ExecutionOrchestrator().execute({
            "ok": True, "subject": "biology", "original_question": "Aa x Aa"
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "biology_engine")
        self.assertEqual(result["executions"][0]["validation"]["status"], "ready_with_checks")

    def test_cell_geometry_route_executes_and_validates(self):
        result = ExecutionOrchestrator().execute({
            "ok": True, "subject": "biology",
            "original_question": "Cell surface area to volume radius=2 um"
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "biology_engine")
        self.assertEqual(result["executions"][0]["validation"]["status"], "ready_with_checks")

    def test_membrane_diffusion_route_executes_and_validates(self):
        result = ExecutionOrchestrator().execute({
            "ok": True, "subject": "biology",
            "original_question": "Fick diffusion D=1e-9 area=0.01 delta C=2 thickness=1e-6"
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "biology_engine")
        self.assertEqual(result["executions"][0]["validation"]["status"], "ready_with_checks")

    def test_geography_route_executes_and_validates(self):
        result = ExecutionOrchestrator().execute({
            "ok": True, "subject": "geography",
            "original_question": "coordinates: 23.8103, 90.4125 and 22.3569, 91.7832"
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["executions"][0]["capability"], "geography_engine")
        self.assertEqual(result["executions"][0]["validation"]["status"], "ready_with_checks")

    def test_tampered_biology_output_is_blocked(self):
        result = BiologyEngine().execute("Aa x Aa")
        result["result"]["genotype_counts"]["AA"] = 99
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_malformed_biology_probability_is_blocked(self):
        result = BiologyEngine().execute("Aa x Aa")
        result["result"]["genotype_probabilities"]["Aa"] = "not-a-number"
        check = EngineOutputValidator().validate("biology_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")

    def test_tampered_geography_output_is_blocked(self):
        result = GeographyEngine().execute("coordinates: 23.8, 90.4 and 22.3, 91.7")
        result["result"]["great_circle_distance_km"] = 1
        check = EngineOutputValidator().validate("geography_engine", result)
        self.assertEqual(check["status"], "blocked_invalid_output")


if __name__ == "__main__":
    unittest.main()
