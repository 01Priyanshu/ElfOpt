import unittest

from elfopt.calculator import Calculator, CalculatorError
from elfopt.puzzles import Puzzle


class TestCalculator(unittest.TestCase):

    def setUp(self):
        self.puzzle = Puzzle(
            id="test_001",
            starting_values=(3, 5),
            targets=(8, 15),
            value_limit=100,
            registers=48
        )

        self.calculator = Calculator(self.puzzle)

    def test_addition(self):
        result = self.calculator.execute(["+", 0, 1, 2])
        self.assertEqual(result, 8)

    def test_subtraction(self):
        result = self.calculator.execute(["-", 1, 0, 2])
        self.assertEqual(result, 2)

    def test_multiplication(self):
        result = self.calculator.execute(["*", 0, 1, 2])
        self.assertEqual(result, 15)

    def test_exact_division(self):
        result = self.calculator.execute(["/", 0, 0, 2])
        self.assertEqual(result, 1)

    def test_nonexact_division(self):
        with self.assertRaises(CalculatorError):
            self.calculator.execute(["/", 1, 0, 2])

    def test_undefined_register(self):
        with self.assertRaises(CalculatorError):
            self.calculator.execute(["+", 0, 5, 2])

    def test_invalid_register(self):
        with self.assertRaises(CalculatorError):
            self.calculator.execute(["+", 0, 1, 48])

    def test_invalid_operator(self):
        with self.assertRaises(CalculatorError):
            self.calculator.execute(["^", 0, 1, 2])

    def test_negative_result(self):
        with self.assertRaises(CalculatorError):
            self.calculator.execute(["-", 0, 1, 2])

    def test_value_limit(self):
        self.calculator.execute(["*", 1, 1, 2])

        with self.assertRaises(CalculatorError):
            self.calculator.execute(["*", 2, 2, 3])

    def test_register_overwrite(self):
        self.calculator.execute(["+", 0, 1, 0])
        self.assertEqual(self.calculator.registers[0], 8)

    def test_target_completion(self):
        self.calculator.execute(["+", 0, 1, 2])
        self.calculator.execute(["*", 0, 1, 2])

        self.assertTrue(self.calculator.is_complete())
        self.assertEqual(self.calculator.instruction_count, 2)


if __name__ == "__main__":
    unittest.main()
