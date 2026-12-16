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


    def test_non_text_content_is_rejected_instead_of_stringified(self):
        self.assertFalse(validate_response({
            "blocks": [{"type": "paragraph", "content": {"malicious": "object"}}]
        })["ok"])

    def test_table_rejects_nested_objects_and_mismatched_rows(self):
        nested = validate_response({
            "blocks": [{"type": "table", "headers": ["A"], "rows": [[{"x": 1}]]}]
        })
        mismatch = validate_response({
            "blocks": [{"type": "table", "headers": ["A", "B"], "rows": [["only one"]]}]
        })
        self.assertFalse(nested["ok"])
        self.assertFalse(mismatch["ok"])

    def test_table_cell_budget_is_enforced(self):
        result = validate_response({
            "blocks": [{"type": "table", "headers": ["A"] * 12, "rows": [["x"] * 12 for _ in range(50)]}]
        })
        self.assertFalse(result["ok"])
        self.assertIn("too many table cells", result["error"])

    def test_total_text_budget_is_enforced(self):
        result = validate_response({
            "blocks": [{"type": "paragraph", "content": "x" * 12000} for _ in range(3)]
        })
        self.assertFalse(result["ok"])
        self.assertIn("total text budget", result["error"])

    def test_lists_require_bounded_non_empty_strings(self):
        invalid = validate_response({"blocks": [{"type": "bullet_list", "items": ["ok", 3]}]})
        empty = validate_response({"blocks": [{"type": "numbered_list", "items": [" "]}]})
        self.assertFalse(invalid["ok"])
        self.assertFalse(empty["ok"])

    def test_source_supported_requires_explicit_boolean_true(self):
        result = validate_response({
            "blocks": [{"type": "paragraph", "content": "A claim."}],
            "source_supported": "yes",
        })
        self.assertFalse(result["source_supported"])

if __name__ == "__main__":
    unittest.main()
