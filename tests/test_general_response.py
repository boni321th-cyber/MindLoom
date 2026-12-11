import json
import unittest
from types import SimpleNamespace

from src.ai_engine import AIEngine


class GeneralResponseTests(unittest.TestCase):
    def test_generate_response_returns_validated_typed_blocks(self):
        payload = {
            "title": "Translation",
            "blocks": [
                {"type": "paragraph", "content": "আমি স্কুলে যাই।"},
                {"type": "warning", "content": "Translation is AI-generated."},
            ],
        }
        message = SimpleNamespace(content=json.dumps(payload, ensure_ascii=False))
        choice = SimpleNamespace(message=message, finish_reason="stop")
        completions = SimpleNamespace(
            create=lambda **kwargs: SimpleNamespace(choices=[choice])
        )
        engine = AIEngine.__new__(AIEngine)
        engine.client = SimpleNamespace(
            chat=SimpleNamespace(completions=completions)
        )
        engine.models = ["test-model"]

        result = engine.generate_response(
            "english", "Translate: I go to school.", "Bengali",
            "beginner", intent="translate",
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["blocks"][0]["content"], "আমি স্কুলে যাই।")
        self.assertFalse(result["source_supported"])
        self.assertIn("no independent factual verification", result["verification"])


if __name__ == "__main__":
    unittest.main()
