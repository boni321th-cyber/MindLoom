import unittest

from src.engines.demand_driven_subject_engine import (
    CapabilitySpec, DemandDrivenSubjectEngine,
)


def _handler(payload):
    return {"ok": True, "answer": payload["value"] + 1}


class DemandDrivenSubjectEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = DemandDrivenSubjectEngine("biology", "Biology")
        self.loads = []
        self.engine.declare_capability(CapabilitySpec(
            "concept_explanation", "Explain a Biology concept",
            lambda: (self.loads.append("loaded") or _handler),
            required_fields=("value",),
        ))

    def test_capability_is_not_loaded_at_engine_construction(self):
        self.assertEqual(self.loads, [])
        self.assertEqual(self.engine.capability_manifest()[0]["state"], "available")

    def test_first_demand_loads_and_executes_capability(self):
        result = self.engine.execute("concept_explanation", {"value": 4})
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["answer"], 5)
        self.assertEqual(self.loads, ["loaded"])
        self.assertEqual(self.engine.capability_manifest()[0]["state"], "loaded")

    def test_repeated_demand_reuses_loaded_capability(self):
        self.engine.execute("concept_explanation", {"value": 1})
        self.engine.execute("concept_explanation", {"value": 2})
        self.assertEqual(self.loads, ["loaded"])

    def test_unknown_capability_creates_build_proposal_not_runtime_code(self):
        result = self.engine.execute("cell_image_segmentation", {})
        self.assertEqual(result["status"], "build_required")
        self.assertEqual(result["proposal"]["status"], "approval_required")
        self.assertIn("security review", result["proposal"]["required_evidence"])
        self.assertEqual(self.loads, [])

    def test_required_input_is_validated_before_loading(self):
        result = self.engine.execute("concept_explanation", {})
        self.assertEqual(result["status"], "invalid_input")
        self.assertEqual(self.loads, [])

    def test_disabled_capability_cannot_execute(self):
        self.engine.disable("concept_explanation")
        result = self.engine.execute("concept_explanation", {"value": 1})
        self.assertEqual(result["status"], "capability_disabled")
        self.assertEqual(self.loads, [])

    def test_disabled_capability_can_be_reenabled(self):
        self.engine.disable("concept_explanation")
        self.engine.enable("concept_explanation")
        self.assertTrue(self.engine.execute("concept_explanation", {"value": 1})["ok"])


    def test_capability_ids_and_specs_require_strict_text_contracts(self):
        with self.assertRaises(TypeError):
            self.engine.declare_capability({"capability_id": "fake"})
        with self.assertRaises(TypeError):
            self.engine.declare_capability(CapabilitySpec(
                123, "invalid id", lambda: _handler
            ))
        with self.assertRaises(TypeError):
            self.engine.declare_capability(CapabilitySpec(
                "bad_fields", "invalid fields", lambda: _handler,
                required_fields=("value", 3)
            ))
        self.assertEqual(
            self.engine.execute({"capability": "concept_explanation"}, {"value": 1})["error"],
            "capability_id_must_be_text",
        )
        self.assertEqual(
            self.engine.plan(None)["error"], "capability_id_must_be_text"
        )

    def test_capability_declaration_rejects_duplicate_ids(self):
        spec = CapabilitySpec("second_tool", "Second tool", lambda: _handler)
        self.engine.declare_capability(spec)
        with self.assertRaises(ValueError):
            self.engine.declare_capability(spec)
        self.assertEqual(
            [row["capability_id"] for row in self.engine.capability_manifest()],
            ["concept_explanation", "second_tool"],
        )

    def test_bad_loader_fails_closed(self):
        broken = DemandDrivenSubjectEngine("geography", "Geography")
        broken.declare_capability(CapabilitySpec(
            "map_analysis", "Analyze a map",
            lambda: (_ for _ in ()).throw(RuntimeError("unavailable")),
        ))
        result = broken.execute("map_analysis", {})
        self.assertEqual(result["status"], "load_failed")

    def test_non_dict_input_is_rejected(self):
        result = self.engine.execute("concept_explanation", [])
        self.assertEqual(result["status"], "invalid_input")

    def test_invalid_handler_output_is_rejected(self):
        bad = DemandDrivenSubjectEngine("ict", "ICT")
        bad.declare_capability(CapabilitySpec("logic", "Logic", lambda: lambda _: "bad"))
        self.assertEqual(bad.execute("logic", {})["status"], "invalid_engine_output")


if __name__ == "__main__":
    unittest.main()
