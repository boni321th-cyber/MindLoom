import unittest

from src.engines.chemistry_engine import ChemistryEngine
from src.engines.global_core import GlobalCore
from src.engines.mathematics_engine import MathematicsEngine
from src.engines.physics_engine import PhysicsEngine


class SubjectEnginePolicyTests(unittest.TestCase):
    def test_only_three_subject_engines_are_registered(self):
        core = GlobalCore()
        self.assertEqual(set(core.subjects), {"mathematics", "physics", "chemistry"})
        self.assertEqual(
            set(core.global_ai_subjects),
            {"biology", "geography", "ict", "statistics", "economics",
             "bangla", "english", "history", "science", "general"},
        )

    def test_non_core_subjects_are_routed_to_shared_global_ai(self):
        core = GlobalCore()
        for subject in core.global_ai_subjects:
            with self.subTest(subject=subject):
                result = core.route(subject, "domain_query", {"query": "Explain the topic"})
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "global_ai_required")
                self.assertEqual(result["engine"], "global_ai_engine")

    def test_only_core_engines_are_instantiated(self):
        core = GlobalCore()
        for subject in ("mathematics", "physics", "chemistry"):
            result = core.route(subject, "knowledge_search", {"query": "test query"})
            self.assertIn("subject", result)
        self.assertEqual(set(core.health()["instantiated_subjects"]),
                         {"mathematics", "physics", "chemistry"})

    def test_mathematics_engine_exposes_one_unified_engine(self):
        engine = MathematicsEngine()
        ids = {row["capability_id"] for row in engine.capability_manifest()}
        self.assertIn("domain_query", ids)
        self.assertIn("linear_equation", ids)
        self.assertIn("knowledge_search", ids)

    def test_physics_engine_exposes_one_unified_engine(self):
        engine = PhysicsEngine()
        ids = {row["capability_id"] for row in engine.capability_manifest()}
        self.assertTrue({"domain_query", "projectile_motion", "linear_kinematics",
                         "work_and_energy"}.issubset(ids))

    def test_chemistry_engine_exposes_one_unified_engine(self):
        engine = ChemistryEngine()
        ids = {row["capability_id"] for row in engine.capability_manifest()}
        self.assertTrue({"domain_query", "molecule_analysis", "reaction_balance",
                         "chemical_equilibrium"}.issubset(ids))


if __name__ == "__main__":
    unittest.main()
