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

    def test_rejects_non_text_title_and_block_content(self):
        self.assertFalse(validate_response({
            "title": {"unexpected": "object"},
            "blocks": [{"type": "paragraph", "content": "valid"}],
        })["ok"])
        self.assertFalse(validate_response({
            "blocks": [{"type": "paragraph", "content": {"not": "text"}}],
        })["ok"])

    def test_rejects_non_text_table_cells_and_list_items(self):
        self.assertFalse(validate_response({
            "blocks": [{"type": "table", "headers": ["A"], "rows": [[{"value": 1}]]}],
        })["ok"])
        self.assertFalse(validate_response({
            "blocks": [{"type": "bullet_list", "items": ["valid", 123]}],
        })["ok"])

    def test_rejects_non_boolean_source_support_claim(self):
        self.assertFalse(validate_response({
            "source_supported": "yes",
            "blocks": [{"type": "paragraph", "content": "Text"}],
        })["ok"])


if __name__ == "__main__":
    unittest.main()
