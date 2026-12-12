import unittest
from src.engines.ict_lesson import binary_conversion_lesson, binary_arithmetic_lesson, logic_gate_lesson


class ICTLessonTests(unittest.TestCase):
    def texts(self, lesson):
        self.assertIsNotNone(lesson)
        return " ".join(step["text"] for step in lesson["steps"])

    def test_binary_decimal_octal_hex_conversions(self):
        self.assertIn("১০₁₀", self.texts(binary_conversion_lesson("1010 binary")))
        self.assertIn("(1010)₂", self.texts(binary_conversion_lesson("10 to binary")))
        self.assertIn("১৫₁₀", self.texts(binary_conversion_lesson("17 octal")))
        self.assertIn("২৫৫₁₀", self.texts(binary_conversion_lesson("FF hex")))
        self.assertIn("(FF)_16", self.texts(binary_conversion_lesson("255 to hexadecimal")))

    def test_binary_arithmetic(self):
        self.assertIn("(1100)₂", self.texts(binary_arithmetic_lesson("1010 + 10")))
        self.assertIn("(1000)₂", self.texts(binary_arithmetic_lesson("10000 - 1000")))
        self.assertIn("(110)₂", self.texts(binary_arithmetic_lesson("10 × 11")))
        self.assertIsNone(binary_arithmetic_lesson("10 - 11"))

    def test_logic_gates_and_truth_table(self):
        self.assertIn("XOR(1, 0) = 1", self.texts(logic_gate_lesson("XOR 1 0")))
        table = self.texts(logic_gate_lesson("AND truth table"))
        self.assertIn("0 | 0 | 0", table)
        self.assertIn("1 | 1 | 1", table)
        self.assertIn("0 | 1 | 1", self.texts(logic_gate_lesson("NAND truth table")))

    def test_invalid_or_ambiguous_inputs(self):
        self.assertIsNone(binary_conversion_lesson("102 binary"))
        self.assertIsNone(binary_conversion_lesson("number system"))
        self.assertIsNone(logic_gate_lesson("AND 1"))
        self.assertIsNone(logic_gate_lesson("NOT 1 0"))

    def test_step_contract(self):
        lesson = logic_gate_lesson("OR 0 1")
        self.assertTrue(all("say" in step and "text" in step for step in lesson["steps"]))


if __name__ == "__main__":
    unittest.main()
