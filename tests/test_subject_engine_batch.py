import unittest

from src.engines.biology_engine import BiologyEngine
from src.engines.chemistry_engine import ChemistryEngine
from src.engines.ict_engine import ICTEngine
from src.engines.statistics_engine import StatisticsEngine
from src.engines.economics_engine import EconomicsEngine
from src.engines.physics_engine import PhysicsEngine
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.global_core import GlobalCore


class SubjectEngineBatchTests(unittest.TestCase):
    def test_all_subjects_share_source_grounded_contract(self):
        engines = [BiologyEngine(), ChemistryEngine(), GeographyEngine(),
                   ICTEngine(), MathematicsEngine(), PhysicsEngine(),
                   StatisticsEngine(), EconomicsEngine()]
        for engine in engines:
            with self.subTest(subject=engine.subject_id):
                self.assertEqual(engine.coverage()["approved_passages"], 0)
                self.assertEqual(engine.coverage()["pending_passages"], 0)
                self.assertIn("knowledge_search",
                              {item["capability_id"] for item in engine.capability_manifest()})

    def test_all_subjects_expose_open_domain_query_without_topic_catalogues(self):
        engines = [BiologyEngine(), ChemistryEngine(), GeographyEngine(),
                   ICTEngine(), MathematicsEngine(), PhysicsEngine(),
                   StatisticsEngine(), EconomicsEngine()]
        for engine in engines:
            with self.subTest(subject=engine.subject_id):
                manifest = {item["capability_id"] for item in engine.capability_manifest()}
                self.assertIn("domain_query", manifest)
                self.assertIn("knowledge_search", manifest)
                result = engine.execute("domain_query", {
                    "query": "an arbitrary question outside any predefined chapter list"})
                self.assertTrue(result["ok"])
                self.assertEqual(result["result"]["matches"], [])
                self.assertEqual(result["result"]["status"], "no_approved_evidence")
                self.assertEqual(result["result"]["citations"], [])
                self.assertIsNotNone(result["result"]["warning"])


    def test_domain_query_rejects_non_text_and_oversized_queries(self):
        engine = BiologyEngine()
        self.assertEqual(engine.execute("domain_query", {"query": 123})["result"]["error"],
                         "query_must_be_text")
        self.assertEqual(engine.execute("domain_query", {"query": "x" * 4097})["result"]["error"],
                         "query_too_long")

    def test_biology_never_imports_preapproved_content(self):
        e = BiologyEngine()
        result = e.ingest_source_passages([{
            "id": "passage-1", "text": "Caller-supplied passage",
            "review_status": "approved",
            "source": {"title": "Supplied source", "locator": "page 1"}
        }])
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(e.coverage()["approved_passages"], 0)
        self.assertFalse(e.review_passage("passage-1", True))
        self.assertTrue(e.review_passage("passage-1", True, reviewer="test reviewer",
                                          rationale="Isolated unit test review"))
        found = e.execute("knowledge_search", {"query": "supplied"})
        self.assertEqual(len(found["result"]["matches"]), 1)
        self.assertEqual(found["result"]["status"], "evidence_found")
        self.assertEqual(len(found["result"]["citations"]), 1)
        self.assertEqual(found["result"]["citations"][0]["locator"], "page 1")

    def test_pdf_pages_enter_pending_source_review_state(self):
        e = GeographyEngine()
        digest = "a" * 64
        result = e.ingest_document_result({
            "ok": True,
            "source": {"title": "Uploaded source", "filename": "source.pdf",
                       "subject": "geography", "sha256": digest},
            "pages": [
                {"page": 3, "text": "Extracted page text for source review.",
                 "status": "extracted"},
                {"page": 4, "text": "", "status": "ocr_required"},
            ],
        })
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["rejected"], 1)
        self.assertFalse(result["auto_approved"])
        self.assertEqual(e.coverage()["approved_passages"], 0)
        self.assertEqual(e.coverage()["pending_passages"], 1)

    def test_ict_base_conversion(self):
        r = ICTEngine().execute("base_conversion", {"value": "101101", "source_base": 2, "target_base": 16})
        self.assertEqual(r["result"]["result"], "2D")

    def test_ict_truth_table(self):
        r = ICTEngine().execute("truth_table", {"operator": "XOR"})
        self.assertEqual([x["Y"] for x in r["result"]["rows"]], [0, 1, 1, 0])

    def test_statistics_descriptive(self):
        r = StatisticsEngine().execute("descriptive_statistics", {"values": [1, 2, 2, 3]})
        self.assertEqual(r["result"]["mean"], 2)
        self.assertEqual(r["result"]["median"], 2)
        self.assertEqual(r["result"]["modes"], [2])

    def test_statistics_frequency(self):
        r = StatisticsEngine().execute("frequency_table", {"values": [2, 1, 2]})
        self.assertEqual(r["result"]["total"], 3)
        self.assertEqual(r["result"]["table"][1]["frequency"], 2)

    def test_statistics_rejects_non_finite_frequency_values(self):
        engine = StatisticsEngine()
        for values in ([1, float("nan")], [1, float("inf")], [float("-inf")]):
            with self.subTest(values=values):
                self.assertFalse(engine.execute("frequency_table", {"values": values})["ok"])

    def test_statistics_rejects_boolean_measurements(self):
        engine = StatisticsEngine()
        self.assertFalse(engine.execute("descriptive_statistics", {"values": [1, True, 3]})["ok"])
        self.assertFalse(engine.execute("frequency_table", {"values": [False, 1]})["ok"])

    def test_statistics_rejects_overflowed_derived_results(self):
        engine = StatisticsEngine()
        result = engine.execute("descriptive_statistics", {
            "values": [-1e308, 1e308]})
        self.assertFalse(result["ok"])

    def test_statistics_reports_quartile_convention(self):
        result = StatisticsEngine().execute("descriptive_statistics", {"values": [1, 2, 3, 4]})
        self.assertEqual(result["result"]["quartile_method"],
                         "linear interpolation at (n - 1) * p")

    def test_economics_equilibrium(self):
        r = EconomicsEngine().execute("market_equilibrium", {
            "demand_intercept": 100, "demand_slope": 2,
            "supply_intercept": 10, "supply_slope": 1})
        self.assertAlmostEqual(r["result"]["equilibrium_price"], 30)
        self.assertAlmostEqual(r["result"]["equilibrium_quantity"], 40)

    def test_economics_market_surplus_and_nan_rejection(self):
        engine = EconomicsEngine()
        result = engine.execute("market_equilibrium", {
            "demand_intercept": 100, "demand_slope": 2,
            "supply_intercept": 10, "supply_slope": 1})
        self.assertAlmostEqual(result["result"]["consumer_surplus"], 400)
        self.assertAlmostEqual(result["result"]["producer_surplus"], 800)
        invalid = engine.execute("market_equilibrium", {
            "demand_intercept": float("nan"), "demand_slope": 2,
            "supply_intercept": 10, "supply_slope": 1})
        self.assertFalse(invalid["ok"])

    def test_economics_arc_elasticity(self):
        r = EconomicsEngine().execute("price_elasticity", {
            "quantity_initial": 100, "quantity_final": 80,
            "price_initial": 10, "price_final": 12})
        self.assertAlmostEqual(r["result"]["arc_price_elasticity"], -1.2222222222)

    def test_chemistry_declares_lazy_adapters(self):
        e = ChemistryEngine()
        ids = {x["capability_id"] for x in e.capability_manifest()}
        self.assertTrue({"knowledge_search", "molecule_analysis", "reaction_balance",
                         "chemical_equilibrium"}.issubset(ids))
        self.assertTrue(all(x["state"] == "available" for x in e.capability_manifest()))

    def test_chemistry_reaction_balancing(self):
        from unittest.mock import patch
        import src.engines.chemistry_engine as chemistry
        with patch.object(chemistry, "_chempy", wraps=chemistry._chempy):
            result = ChemistryEngine().execute("reaction_balance", {
                "reactants": ["H2", "O2"], "products": ["H2O"]})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["reactants"], {"H2": 2, "O2": 1})
        self.assertEqual(result["result"]["products"], {"H2O": 2})

    def test_chemistry_nested_formula_balancing(self):
        from src.engines.chemistry_engine import _balance_internal
        result = _balance_internal(
            ["Ca(OH)2", "H3PO4"], ["Ca3(PO4)2", "H2O"])
        self.assertEqual(result["coefficients"], [3, 2, 1, 6])

    def test_physics_projectile(self):
        r = PhysicsEngine().execute("projectile_motion", {"speed_m_s": 20, "angle_deg": 45})
        self.assertAlmostEqual(r["result"]["maximum_height_m"], 10.1971621, places=5)
        self.assertGreater(r["result"]["flight_time_s"], 0)

    def test_math_linear_equation(self):
        r = MathematicsEngine().execute("linear_equation", {"equation": "2x+3=11"})
        self.assertEqual(r["result"]["solutions"], ["4"])

    def test_biology_dna_sequence_analysis(self):
        result = BiologyEngine().execute(
            "dna_sequence_analysis", {"sequence": "acgtn"}
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["length_bases"], 5)
        self.assertEqual(result["result"]["reverse_complement"], "NACGT")
        self.assertEqual(result["result"]["rna_transcript"], "ACGUN")
        self.assertAlmostEqual(result["result"]["gc_percent_of_known_bases"], 50.0)

    def test_biology_rejects_invalid_sequence(self):
        result = BiologyEngine().execute(
            "dna_sequence_analysis", {"sequence": "ACGTXYZ"}
        )
        self.assertFalse(result["ok"])
        self.assertEqual(result["result"]["error"], "sequence_contains_invalid_bases")

    def test_geography_great_circle_distance(self):
        result = GeographyEngine().execute("great_circle_distance", {
            "lat1": 0, "lon1": 0, "lat2": 0, "lon2": 1
        })
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["great_circle_distance_km"], 111.195, delta=0.1)
        self.assertAlmostEqual(result["result"]["initial_bearing_deg"], 90.0)

    def test_geography_polygon_area(self):
        result = GeographyEngine().execute("spherical_polygon_area", {
            "coordinates": [[0, 0], [0, 1], [1, 1], [1, 0]]
        })
        self.assertTrue(result["ok"])
        self.assertGreater(result["result"]["area_km2"], 12000)
        self.assertLess(result["result"]["area_km2"], 13000)

    def test_math_quadratic_equation(self):
        result = MathematicsEngine().execute(
            "linear_equation", {"equation": "x^2-5x+6=0"}
        )
        self.assertTrue(result["ok"])
        self.assertEqual(set(result["result"]["solutions"]), {"2", "3"})
        self.assertEqual(result["result"]["degree"], 2)

    def test_physics_linear_kinematics(self):
        result = PhysicsEngine().execute("linear_kinematics", {
            "initial_velocity_m_s": 4, "acceleration_m_s2": 3, "time_s": 5
        })
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["final_velocity_m_s"], 19)
        self.assertAlmostEqual(result["result"]["displacement_m"], 57.5)

    def test_physics_work_and_energy(self):
        result = PhysicsEngine().execute("work_and_energy", {
            "force_n": 10, "displacement_m": 3, "angle_deg": 60,
            "mass_kg": 2, "speed_m_s": 4
        })
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["work_j"], 15)
        self.assertAlmostEqual(result["result"]["kinetic_energy_j"], 16)

    def test_ict_boolean_expression_truth_table(self):
        result = ICTEngine().execute("boolean_expression_truth_table", {
            "expression": "A AND (B OR NOT C)"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["row_count"], 8)
        self.assertEqual(result["result"]["variables"], ["A", "B", "C"])

    def test_ict_rejects_non_digit_base_conversion_input(self):
        result = ICTEngine().execute("base_conversion", {
            "value": "1_0", "source_base": 2, "target_base": 10})
        self.assertFalse(result["ok"])

    def test_statistics_sample_variance_and_quartiles(self):
        result = StatisticsEngine().execute("descriptive_statistics", {
            "values": [1, 2, 3, 4]})
        self.assertAlmostEqual(result["result"]["sample_variance"], 1.6666666667)
        self.assertAlmostEqual(result["result"]["first_quartile"], 1.75)
        self.assertAlmostEqual(result["result"]["third_quartile"], 3.25)

    def test_statistics_pearson_correlation(self):
        result = StatisticsEngine().execute("pearson_correlation", {
            "x": [1, 2, 3], "y": [2, 4, 6]})
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["pearson_r"], 1.0)

    def test_math_subject_engine_avoids_duplicate_symbolic_execution(self):
        from src.engines.execution_orchestrator import ExecutionOrchestrator
        result = ExecutionOrchestrator().execute({
            "ok": True, "subject": "mathematics", "intent": "solve",
            "original_question": "Solve 2x+3=11",
            "equation": "2x+3=11",
            "engine_capability": "linear_equation",
            "engine_payload": {"equation": "2x+3=11"},
        })
        self.assertEqual(len(result["executions"]), 1)
        self.assertEqual(result["executions"][0]["capability"], "linear_equation")
        self.assertTrue(result["executions"][0]["ok"])

    def test_global_core_process_instance_is_reused(self):
        from src.engines.global_core import get_global_core
        self.assertIs(get_global_core(), get_global_core())

    def test_global_core_lazy_subject_routing(self):
        core = GlobalCore()
        self.assertEqual(core.health()["instantiated_subjects"], [])
        r = core.route("ict", "base_conversion", {"value": "1111", "source_base": 2, "target_base": 10})
        self.assertEqual(r["result"]["result"], "15")
        self.assertEqual(core.health()["instantiated_subjects"], ["ict"])

    def test_orchestrator_executes_unified_subject_engine(self):
        from src.engines.execution_orchestrator import ExecutionOrchestrator
        route = {
            "ok": True, "subject": "physics", "intent": "calculate",
            "original_question": "u=4, a=3, t=5",
            "engine_capability": "linear_kinematics",
            "engine_payload": {
                "initial_velocity_m_s": 4,
                "acceleration_m_s2": 3,
                "time_s": 5,
            },
        }
        result = ExecutionOrchestrator().execute(route)
        self.assertEqual(result["status"], "executed")
        execution = next(item for item in result["executions"]
                         if item.get("capability") == "linear_kinematics")
        self.assertTrue(execution["ok"])
        self.assertEqual(execution["release_status"], "ready_with_checks")
        self.assertAlmostEqual(execution["result"]["final_velocity_m_s"], 19)
        self.assertIn("kinematics_recomputed", execution["validation"]["checks"])

    def test_global_core_rejects_unknown_subject(self):
        self.assertEqual(GlobalCore().route("astronomy", "x", {})["status"], "unknown_subject")


    def test_biology_sequence_analysis_handles_large_input_efficiently(self):
        result = BiologyEngine().execute("dna_sequence_analysis", {
            "sequence": "ACGT" * 10000})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["length_bases"], 40000)
        self.assertEqual(result["result"]["base_counts"]["A"], 10000)

    def test_geography_rejects_degenerate_and_boolean_polygons(self):
        engine = GeographyEngine()
        repeated = engine.execute("spherical_polygon_area", {
            "coordinates": [[0, 0], [0, 0], [0, 0]]})
        boolean_coordinate = engine.execute("great_circle_distance", {
            "lat1": True, "lon1": 0, "lat2": 1, "lon2": 1})
        self.assertFalse(repeated["ok"])
        self.assertFalse(boolean_coordinate["ok"])

    def test_chemistry_rejects_excessively_nested_formula(self):
        from src.engines.chemistry_engine import _parse_formula
        formula = "(" * 40 + "H" + ")" * 40
        with self.assertRaises(ValueError):
            _parse_formula(formula)

    def test_physics_rejects_overflowed_derived_results(self):
        engine = PhysicsEngine()
        projectile = engine.execute("projectile_motion", {
            "speed_m_s": 1e308, "angle_deg": 45})
        kinematics = engine.execute("linear_kinematics", {
            "initial_velocity_m_s": 1e308, "acceleration_m_s2": 1e308,
            "time_s": 1e308})
        energy = engine.execute("work_and_energy", {
            "force_n": 1e308, "displacement_m": 1e308,
            "mass_kg": 1e308, "speed_m_s": 1e308})
        self.assertFalse(projectile["ok"])
        self.assertFalse(kinematics["ok"])
        self.assertFalse(energy["ok"])

    def test_economics_rejects_overflowed_surplus(self):
        result = EconomicsEngine().execute("market_equilibrium", {
            "demand_intercept": 1e308, "demand_slope": 1e-308,
            "supply_intercept": 0, "supply_slope": 1e-308})
        self.assertFalse(result["ok"])

    def test_ict_rejects_oversized_base_input_and_expression(self):
        engine = ICTEngine()
        number = engine.execute("base_conversion", {
            "value": "1" * 5000, "source_base": 2, "target_base": 10})
        expression = engine.execute("boolean_expression_truth_table", {
            "expression": " AND ".join(["A"] * 90)})
        self.assertFalse(number["ok"])
        self.assertFalse(expression["ok"])

    def test_mathematics_rejects_excessively_complex_expression(self):
        equation = "+".join(["x"] * 80) + "=0"
        result = MathematicsEngine().execute("linear_equation", {"equation": equation})
        self.assertFalse(result["ok"])


    def test_physics_rejects_boolean_measurements(self):
        engine = PhysicsEngine()
        self.assertFalse(engine.execute("projectile_motion", {
            "speed_m_s": True, "angle_deg": 45})["ok"])
        self.assertFalse(engine.execute("linear_kinematics", {
            "initial_velocity_m_s": 1, "acceleration_m_s2": False,
            "time_s": 2})["ok"])
        self.assertFalse(engine.execute("work_and_energy", {
            "force_n": 1, "displacement_m": 2, "mass_kg": 3,
            "speed_m_s": True})["ok"])

    def test_economics_rejects_boolean_measurements(self):
        engine = EconomicsEngine()
        self.assertFalse(engine.execute("market_equilibrium", {
            "demand_intercept": True, "demand_slope": 2,
            "supply_intercept": 1, "supply_slope": 1})["ok"])
        self.assertFalse(engine.execute("price_elasticity", {
            "quantity_initial": 10, "quantity_final": 8,
            "price_initial": True, "price_final": 12})["ok"])

    def test_chemistry_rejects_boolean_thermodynamic_state(self):
        from src.engines.chemistry_engine import _cantera
        result = _cantera({"temperature_k": True, "pressure_atm": 1,
                           "composition": "H2:2, O2:1"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "invalid_thermodynamic_state")


    def test_source_ingestion_rejects_oversized_and_untyped_passages(self):
        engine = BiologyEngine()
        base = {"id": "bounded", "text": "A reviewed source passage.", 
                "source": {"title": "Reference", "locator": "page 1"}}
        oversized = {**base, "id": "too-large", "text": "x" * 50001}
        untyped = {**base, "id": "untyped", "text": {"content": "not plain text"}}
        result = engine.ingest_source_passages([base, oversized, untyped])
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["rejected"], 2)

    def test_source_ingestion_rejects_oversized_batches(self):
        engine = BiologyEngine()
        result = engine.ingest_source_passages([{}] * 501)
        self.assertEqual(result["status"], "ingest_batch_too_large")
        self.assertEqual(result["stored"], 0)

    def test_review_requires_explicit_boolean_and_bounded_audit_details(self):
        engine = BiologyEngine()
        engine.ingest_source_passages([{
            "id": "review-test", "text": "A source passage.",
            "source": {"title": "Reference", "locator": "page 1"},
        }])
        self.assertFalse(engine.review_passage("review-test", "true", reviewer="Reviewer",
                                               rationale="Reason"))
        self.assertFalse(engine.review_passage("review-test", True, reviewer="R" * 161,
                                               rationale="Reason"))
        self.assertTrue(engine.review_passage("review-test", True, reviewer="Reviewer",
                                              rationale="Reason"))

    def test_document_ingestion_rejects_boolean_page_numbers_and_oversized_text(self):
        engine = BiologyEngine()
        digest = "b" * 64
        result = engine.ingest_document_result({
            "ok": True,
            "source": {"title": "Reference", "filename": "notes.pdf",
                       "subject": "biology", "sha256": digest},
            "pages": [
                {"page": True, "text": "Not a real page number.", "status": "extracted"},
                {"page": 2, "text": "x" * 50001, "status": "extracted"},
                {"page": 3, "text": "Valid extracted page content.", "status": "extracted"},
            ],
        })
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["rejected"], 2)
        self.assertFalse(result["auto_approved"])

    def test_review_rejects_non_text_audit_identity_and_rationale(self):
        engine = BiologyEngine()
        engine.ingest_source_passages([{
            "id": "strict-review", "text": "A temporary test passage.",
            "source": {"title": "Temporary test source", "locator": "page 1"},
        }])
        self.assertFalse(engine.review_passage(123, True, reviewer="Reviewer",
                                               rationale="Reason"))
        self.assertFalse(engine.review_passage("strict-review", True, reviewer=object(),
                                               rationale="Reason"))
        self.assertFalse(engine.review_passage("strict-review", True, reviewer="Reviewer",
                                               rationale=object()))
        self.assertEqual(engine.coverage()["pending_passages"], 1)

    def test_ingestion_rejects_non_text_optional_provenance_fields(self):
        engine = BiologyEngine()
        result = engine.ingest_source_passages([{
            "id": "bad-provenance", "text": "Temporary test passage.",
            "source": {"title": "Reference", "locator": "page 1", "publisher": {"name": "fake"}},
        }])
        self.assertEqual(result["accepted"], 0)
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(engine.coverage()["total_passages"], 0)

    def test_domain_query_bounds_search_term_count(self):
        engine = BiologyEngine()
        query = " ".join(f"term{index}" for index in range(257))
        result = engine.execute("domain_query", {"query": query})
        self.assertFalse(result["ok"])
        self.assertEqual(result["result"]["error"], "query_has_too_many_terms")

if __name__ == "__main__":
    unittest.main()
