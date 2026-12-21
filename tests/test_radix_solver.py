import unittest

from elfopt.puzzles import Puzzle
from elfopt.radix_solver import solve_radix, to_radix_digits
from elfopt.validator import validate_program


class TestRadixSolver(unittest.TestCase):

    def test_binary_conversion(self):
        self.assertEqual(
            to_radix_digits(13, 2),
            [1, 1, 0, 1]
        )

    def test_hexadecimal_conversion(self):
        self.assertEqual(
            to_radix_digits(255, 16),
            [15, 15]
        )

    def test_multiple_bases(self):
        puzzle = Puzzle(
            "test",
            (3, 5),
            (125, 1000, 999999),
            1000000,
            48
        )

        for base in (4, 8, 16, 24, 32):
            with self.subTest(base=base):
                program = solve_radix(puzzle, base)
                validate_program(puzzle, program)

    def test_small_value_limit(self):
        puzzle = Puzzle(
            "small",
            (3,),
            (1, 2, 5, 7),
            7,
            48
        )

        validate_program(
            puzzle,
            solve_radix(puzzle, 16)
        )

    def test_large_integer(self):
        puzzle = Puzzle(
            "large",
            (7,),
            (987654321012345678,),
            10**18,
            48
        )

        validate_program(
            puzzle,
            solve_radix(puzzle, 32)
        )

    def test_determinism(self):
        puzzle = Puzzle(
            "test",
            (3,),
            (12345, 12346),
            100000,
            48
        )

        self.assertEqual(
            solve_radix(puzzle, 16),
            solve_radix(puzzle, 16)
        )


if __name__ == "__main__":
    unittest.main()
