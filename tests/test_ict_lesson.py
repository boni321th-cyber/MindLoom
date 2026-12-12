import unittest

from src.engines.ict_lesson import binary_conversion_lesson, logic_gate_lesson


class ICTLessonTests(unittest.TestCase):
    def test_binary_to_decimal(self):
        lesson = binary_conversion_lesson("1010 binary")
        self.assertIsNotNone(lesson)
        self.assertTrue(any("১০" in step["text"] for step in lesson["steps"]))

    def test_decimal_to_binary(self):
        lesson = binary_conversion_lesson("10 to binary")
        self.assertTrue(any("1010" in step["text"] for step in lesson["steps"]))

    def test_invalid_binary_and_ambiguous_topic_rejected(self):
        self.assertIsNone(binary_conversion_lesson("102 binary"))
        self.assertIsNone(binary_conversion_lesson("number system"))

    def test_logic_gates(self):
        and_lesson = logic_gate_lesson("AND 1 0")
        xor_lesson = logic_gate_lesson("XOR 1 0")
        not_lesson = logic_gate_lesson("NOT 1")
        self.assertTrue(any("= 0" in step["text"] for step in and_lesson["steps"]))
        self.assertTrue(any("= 1" in step["text"] for step in xor_lesson["steps"]))
        self.assertTrue(any("= 0" in step["text"] for step in not_lesson["steps"]))

    def test_invalid_gate_inputs(self):
        self.assertIsNone(logic_gate_lesson("AND 1"))
        self.assertIsNone(logic_gate_lesson("NOT 1 0"))

    def test_step_contract(self):
        lesson = logic_gate_lesson("OR 0 1")
        self.assertTrue(all("say" in step and "text" in step for step in lesson["steps"]))


if __name__ == "__main__":
    unittest.main()
