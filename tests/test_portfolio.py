import unittest

from elfopt.puzzles import Puzzle
from elfopt.binary_solver import solve_binary
from elfopt.radix_solver import solve_radix
from elfopt.portfolio import (
    select_best_program,
    solve_portfolio
)
from elfopt.validator import validate_program


class TestPortfolio(unittest.TestCase):

    def setUp(self):
        self.puzzle = Puzzle(
            "portfolio_test",
            (3, 5),
            (125, 1024, 123456, 999999),
            1000000,
            48
        )

    def test_valid_program(self):
        program = solve_portfolio(self.puzzle)

        validate_program(self.puzzle, program)

    def test_beats_binary(self):
        result = select_best_program(self.puzzle)

        self.assertLessEqual(
            result.instructions,
            len(solve_binary(self.puzzle))
        )

    def test_beats_radix16(self):
        result = select_best_program(self.puzzle)

        self.assertLessEqual(
            result.instructions,
            len(solve_radix(self.puzzle, 16))
        )

    def test_candidate_count(self):
        result = select_best_program(self.puzzle)

        self.assertEqual(
            result.candidates_evaluated, 9
        )

    def test_determinism(self):
        self.assertEqual(
            solve_portfolio(self.puzzle),
            solve_portfolio(self.puzzle)
        )

    def test_minimum_candidate_selection(self):
        bases = (4, 8, 16, 32)

        result = select_best_program(
            self.puzzle,
            bases
        )

        expected = min(
            [len(solve_binary(self.puzzle))]
            + [
                len(solve_radix(self.puzzle, base))
                for base in bases
            ]
        )

        self.assertEqual(
            result.instructions,
            expected
        )


if __name__ == "__main__":
    unittest.main()
