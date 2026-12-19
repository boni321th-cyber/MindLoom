import unittest

from src.engines.astronomy_engine import AstronomyEngine
from src.engines.bangla_engine import BanglaEngine
from src.engines.biology_engine import BiologyEngine
from src.engines.chemistry_engine import ChemistryEngine
from src.engines.economics_engine import EconomicsEngine
from src.engines.electronics_engine import ElectronicsEngine
from src.engines.english_engine import EnglishEngine
from src.engines.geography_engine import GeographyEngine
from src.engines.global_core import GlobalCore
from src.engines.source_grounded_subject_engine import SourceGroundedSubjectEngine
from src.engines.ict_engine import ICTEngine
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.music_engine import MusicEngine
from src.engines.physics_engine import PhysicsEngine
from src.engines.statistics_engine import StatisticsEngine


class SubjectEnginePolicyTests(unittest.TestCase):
    EXPECTED_SUBJECTS = {
        "mathematics", "physics", "chemistry", "biology", "geography", "ict",
        "economics", "statistics", "electronics", "astronomy", "english", "bangla", "music",
        "history", "computer_science", "business_management", "accounting_finance",
        "psychology", "sociology_anthropology", "political_science", "philosophy_ethics",
        "law", "engineering", "health_sports_science", "arts_design",
    }

    def test_all_twenty_five_subject_engines_are_registered(self):
        core = GlobalCore()
        self.assertEqual(set(core.subjects), self.EXPECTED_SUBJECTS)
        self.assertEqual(set(core.global_ai_subjects), {"general", "science"})

    def test_every_subject_routes_to_its_own_lazy_engine(self):
        core = GlobalCore()
        for subject in sorted(self.EXPECTED_SUBJECTS):
            with self.subTest(subject=subject):
                result = core.route(subject, "domain_query", {"query": "A student question"})
                self.assertTrue(result.get("subject") == subject)
                self.assertNotEqual(result.get("status"), "global_ai_required")
        self.assertEqual(set(core.health()["instantiated_subjects"]), self.EXPECTED_SUBJECTS)

    def test_new_twelve_subject_engines_are_registered_and_source_gated(self):
        new_subjects = {
            "history", "computer_science", "business_management", "accounting_finance",
            "psychology", "sociology_anthropology", "political_science", "philosophy_ethics",
            "law", "engineering", "health_sports_science", "arts_design",
        }
        for subject in new_subjects:
            with self.subTest(subject=subject):
                result = GlobalCore().route(subject, "domain_query", {"query": "Temporary test question"})
                self.assertTrue(result["ok"])
                self.assertEqual(result["result"]["status"], "no_approved_evidence")
                self.assertEqual(result["result"]["approved_passage_count"], 0)

    def test_unreviewed_passages_are_not_retrieved(self):
        engine = SourceGroundedSubjectEngine("test_domain", "Test Domain")
        engine.ingest_source_passages([{
            "id": "temporary-only",
            "text": "A temporary sample concept for isolated testing.",
            "source": {"title": "Temporary test source", "locator": "page 1"},
        }])
        pending = engine.execute("knowledge_search", {"query": "sample concept"})
        self.assertEqual(pending["result"]["status"], "no_approved_evidence")
        # Reviewer text is not authentication: the default policy denies review.
        self.assertFalse(engine.review_passage(
            "temporary-only", True, reviewer="automated-test", rationale="Exercise review gate"
        ))
        self.assertEqual(engine.execute("knowledge_search", {"query": "sample concept"})["result"]["status"],
                         "no_approved_evidence")

        authorized_engine = SourceGroundedSubjectEngine(
            "test_domain", "Test Domain",
            reviewer_authorizer=lambda reviewer, passage_id, decision, rationale:
                reviewer == "trusted-test-reviewer" and passage_id == "temporary-only",
        )
        authorized_engine.ingest_source_passages([{
            "id": "temporary-only",
            "text": "A temporary sample concept for isolated testing.",
            "source": {"title": "Temporary test source", "locator": "page 1"},
        }])
        self.assertTrue(authorized_engine.review_passage(
            "temporary-only", True, reviewer="trusted-test-reviewer",
            rationale="Exercise authorized review gate"
        ))
        approved = authorized_engine.execute("knowledge_search", {"query": "sample concept"})
        self.assertEqual(approved["result"]["status"], "evidence_found")


    def test_all_twenty_five_engines_enforce_text_query_contract(self):
        core = GlobalCore()
        for subject in core.subjects:
            with self.subTest(subject=subject):
                result = core.route(subject, "domain_query", {"query": {"not": "text"}})
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "execution_failed")
                self.assertEqual(result["result"]["error"], "query_must_be_text")

    def test_all_twenty_five_engines_expose_shared_source_capabilities(self):
        core = GlobalCore()
        for subject in core.subjects:
            with self.subTest(subject=subject):
                core.route(subject, "domain_query", {"query": "temporary contract check"})
                manifest = core._instances[subject].capability_manifest()
                ids = {row["capability_id"] for row in manifest}
                self.assertTrue({"domain_query", "knowledge_search"}.issubset(ids))
                self.assertTrue(all(row["state"] in {"available", "loaded", "disabled"}
                                    for row in manifest))

    def test_source_ingestion_rejects_coerced_and_oversized_fields(self):
        engine = SourceGroundedSubjectEngine("test_domain", "Test Domain")
        invalid = [
            {"id": 12, "text": "valid text", "source": {"title": "Title", "locator": "p1"}},
            {"id": "bad-text", "text": {"claim": "not text"}, "source": {"title": "Title", "locator": "p1"}},
            {"id": "bad-title", "text": "valid text", "source": {"title": 123, "locator": "p1"}},
            {"id": "bad-locator", "text": "valid text", "source": {"title": "Title", "locator": []}},
            {"id": "bad-url", "text": "valid text", "source": {"title": "Title", "locator": "p1", "url": ["url"]}},
            {"id": "too-long", "text": "x" * 200001, "source": {"title": "Title", "locator": "p1"}},
        ]
        result = engine.ingest_source_passages(invalid)
        self.assertEqual(result["accepted"], 0)
        self.assertEqual(result["rejected"], len(invalid))
        self.assertEqual(result["stored"], 0)

    def test_document_ingestion_rejects_boolean_page_and_non_text_page_content(self):
        engine = SourceGroundedSubjectEngine("test_domain", "Test Domain")
        digest = "a" * 64
        result = engine.ingest_document_result({
            "ok": True,
            "source": {"subject": "test_domain", "title": "Temporary source",
                       "sha256": digest, "filename": "temporary.pdf"},
            "pages": [
                {"status": "extracted", "page": True, "text": "boolean page"},
                {"status": "extracted", "page": 2, "text": ["not", "text"]},
                {"status": "extracted", "page": 3, "text": "valid temporary page content"},
            ],
        })
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["rejected"], 2)
        self.assertEqual(result["auto_approved"], False)
        stored = engine._knowledge[f"{digest}:page:3"]
        self.assertEqual(stored["source"]["filename"], "temporary.pdf")
        self.assertIsNone(stored["review"])

    def test_source_review_fails_closed_for_bad_or_failing_authorizer(self):
        def broken_authorizer(*args):
            raise RuntimeError("authorization unavailable")
        engine = SourceGroundedSubjectEngine(
            "test_domain", "Test Domain", reviewer_authorizer=broken_authorizer
        )
        engine.ingest_source_passages([{
            "id": "temporary-auth-check",
            "text": "Temporary review authorization check.",
            "source": {"title": "Temporary test source", "locator": "page 1"},
        }])
        self.assertFalse(engine.review_passage(
            "temporary-auth-check", True, reviewer="reviewer", rationale="test"
        ))
        self.assertFalse(engine.review_passage(
            "temporary-auth-check", "yes", reviewer="reviewer", rationale="test"
        ))
        self.assertEqual(
            engine.execute("knowledge_search", {"query": "authorization check"})["result"]["status"],
            "no_approved_evidence",
        )

    def test_global_core_injects_subject_scoped_trusted_review_policy(self):
        calls = []
        def authorizer(subject, reviewer, passage_id, approved, rationale):
            calls.append((subject, reviewer, passage_id, approved, rationale))
            return subject == "history" and reviewer == "trusted-reviewer"

        core = GlobalCore(reviewer_authorizer=authorizer)
        core.route("history", "domain_query", {"query": "temporary test"})
        engine = core._instances["history"]
        engine.ingest_source_passages([{
            "id": "temporary-history-review",
            "text": "Temporary historical evidence for isolated test.",
            "source": {"title": "Temporary test source", "locator": "page 1"},
        }])
        self.assertFalse(engine.review_passage(
            "temporary-history-review", True,
            reviewer="untrusted-reviewer", rationale="test",
        ))
        self.assertTrue(engine.review_passage(
            "temporary-history-review", True,
            reviewer="trusted-reviewer", rationale="test",
        ))
        self.assertEqual(calls[0][0], "history")
        self.assertEqual(calls[1][0], "history")

    def test_global_core_rejects_non_callable_reviewer_policy(self):
        with self.assertRaises(TypeError):
            GlobalCore(reviewer_authorizer="not-a-policy")

    def test_aliases_route_to_canonical_subject_engines(self):
        core = GlobalCore()
        self.assertEqual(core.route("environment", "domain_query", {"query": "question"})["subject"], "geography")
        self.assertEqual(core.route("song", "domain_query", {"query": "question"})["subject"], "music")

    def test_global_ai_handles_only_non_dedicated_contexts(self):
        core = GlobalCore()
        for subject in core.global_ai_subjects:
            with self.subTest(subject=subject):
                result = core.route(subject, "domain_query", {"query": "Explain"})
                self.assertEqual(result["status"], "global_ai_required")
                self.assertEqual(result["engine"], "global_ai_engine")

    def test_existing_eight_engine_classes_remain_available(self):
        engines = [MathematicsEngine(), PhysicsEngine(), ChemistryEngine(), BiologyEngine(),
                   GeographyEngine(), ICTEngine(), EconomicsEngine(), StatisticsEngine()]
        self.assertEqual(len(engines), 8)
        self.assertTrue(all("domain_query" in {x["capability_id"] for x in e.capability_manifest()}
                            for e in engines))

    def test_statistics_engine_runs_scipy_one_sample_t_test(self):
        from src.engines.statistics_engine import StatisticsEngine
        result = StatisticsEngine().execute("one_sample_t_test", {
            "values": [9.8, 10.1, 10.2, 9.9, 10.0],
            "population_mean": 10.0,
            "confidence_level": 0.95,
        })
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["tool"], "SciPy")
        self.assertEqual(result["result"]["degrees_of_freedom"], 4)
        self.assertGreaterEqual(result["result"]["p_value"], 0)
        self.assertLessEqual(result["result"]["p_value"], 1)
        self.assertIn("not the probability", result["result"]["interpretation_limit"])

    def test_new_electronics_engine_solves_ohms_law(self):
        result = ElectronicsEngine().execute("ohms_law", {
            "voltage_v": 12, "current_a": 2, "resistance_ohm": None})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["resistance_ohm"], 6)

    def test_new_astronomy_engine_calculates_kepler_period(self):
        result = AstronomyEngine().execute("kepler_orbital_period", {
            "semi_major_axis_au": 1, "central_mass_solar": 1})
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["result"]["orbital_period_years"], 1, places=5)

    def test_kepler_period_avoids_intermediate_overflow_for_representable_result(self):
        result = AstronomyEngine().execute("kepler_orbital_period", {
            "semi_major_axis_au": 1e100, "central_mass_solar": 1})
        self.assertTrue(result["ok"], result)
        values = result["result"]
        self.assertTrue(all(__import__("math").isfinite(values[key]) and values[key] > 0
                            for key in ("orbital_period_seconds", "orbital_period_days",
                                        "orbital_period_years")))
        self.assertAlmostEqual(values["orbital_period_years"] / (1e150), 1.0, delta=0.02)

    def test_kepler_period_scales_with_sqrt_central_mass(self):
        engine = AstronomyEngine()
        one_solar = engine.execute("kepler_orbital_period", {
            "semi_major_axis_au": 1e40, "central_mass_solar": 1})
        four_solar = engine.execute("kepler_orbital_period", {
            "semi_major_axis_au": 1e40, "central_mass_solar": 4})
        self.assertTrue(one_solar["ok"], one_solar)
        self.assertTrue(four_solar["ok"], four_solar)
        self.assertAlmostEqual(
            one_solar["result"]["orbital_period_seconds"] /
            four_solar["result"]["orbital_period_seconds"], 2.0, places=12)

    def test_new_english_engine_profiles_supplied_text(self):
        result = EnglishEngine().execute("text_profile", {"text": "A clear sentence. Another sentence."})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["word_count"], 5)

    def test_new_bangla_engine_profiles_supplied_text(self):
        result = BanglaEngine().execute("text_profile", {"text": "আমি বাংলা লিখি।"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["bangla_word_count"], 3)

    def test_new_music_engine_converts_midi_pitch(self):
        result = MusicEngine().execute("midi_pitch_frequency", {"midi_note": 69})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["note_name"], "A4")
        self.assertAlmostEqual(result["result"]["frequency_hz"], 440)


if __name__ == "__main__":
    unittest.main()
