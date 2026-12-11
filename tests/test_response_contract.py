import unittest

from src.engines.response_contract import validate_response


class ResponseContractTests(unittest.TestCase):
    def test_accepts_mixed_general_response_blocks(self):
        result = validate_response({
            "title": "Compare two ideas",
            "blocks": [
                {"type": "paragraph", "content": "A short introduction."},
                {"type": "table", "headers": ["A", "B"], "rows": [["one", "two"]]},
                {"type": "bullet_list", "items": ["First", "Second"]},
            ],
        })
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["blocks"]), 3)

    def test_rejects_unknown_block_type(self):
        result = validate_response({"blocks": [{"type": "html", "content": "<script/>"}]})
        self.assertFalse(result["ok"])

    def test_rejects_malformed_table(self):
        result = validate_response({
            "blocks": [{"type": "table", "headers": ["A", "B"], "rows": [["one"]]}]
        })
        self.assertFalse(result["ok"])

    def test_rejects_empty_response(self):
        self.assertFalse(validate_response({"blocks": []})["ok"])


if __name__ == "__main__":
    unittest.main()
