import unittest

from elfopt.arithmetic import find_direct_operation
from elfopt.radix_solver import solve_radix
from elfopt.puzzles import Puzzle
from elfopt.validator import validate_program


class TestArithmeticShortcuts(unittest.TestCase):

    def test_addition(self):
        self.assertEqual(
            find_direct_operation([3, 5], 8),
            ("+", 0, 1)
        )

    def test_subtraction(self):
        self.assertEqual(
            find_direct_operation([3, 10], 7),
            ("-", 1, 0)
        )

    def test_multiplication(self):
        self.assertEqual(
            find_direct_operation([7, 11], 77),
            ("*", 0, 1)
        )

    def test_division(self):
        self.assertEqual(
            find_direct_operation([3, 39], 13),
            ("/", 1, 0)
        )

    def test_no_direct_expression(self):
        self.assertIsNone(
            find_direct_operation([3, 5], 100)
        )

    def test_undefined_registers(self):
        self.assertEqual(
            find_direct_operation([None, 3, 5], 8),
            ("+", 1, 2)
        )

    def test_direct_target_solver(self):
        puzzle = Puzzle(
            "direct",
            (375, 24),
            (9000,),
            10000,
            48
        )

        program = solve_radix(
            puzzle,
            base=16,
            shortcuts=True
        )

        self.assertEqual(len(program), 1)

        validate_program(puzzle, program)

    def test_large_target(self):
        puzzle = Puzzle(
            "large",
            (3, 7),
            (123456789, 987654321),
            10**12,
            48
        )

        program = solve_radix(
            puzzle,
            base=32,
            shortcuts=True
        )

        validate_program(puzzle, program)


if __name__ == "__main__":
    unittest.main()
