import unittest

from elfopt.binary_solver import solve_binary
from elfopt.puzzles import Puzzle
from elfopt.validator import validate_program


class TestBinarySolver(unittest.TestCase):

    def test_single_target(self):
        puzzle = Puzzle("test", (3,), (13,), 100, 48)
        program = solve_binary(puzzle)

        self.assertGreater(len(program), 0)
        validate_program(puzzle, program)

    def test_multiple_targets(self):
        puzzle = Puzzle(
            "test", (3,), (1, 8, 15, 32, 100), 1000, 48
        )

        validate_program(puzzle, solve_binary(puzzle))

    def test_large_integer(self):
        puzzle = Puzzle(
            "test",
            (7,),
            (987654321012345678,),
            10**18,
            48
        )

        validate_program(puzzle, solve_binary(puzzle))

    def test_existing_targets(self):
        puzzle = Puzzle("test", (3, 5), (3, 5), 100, 48)

        self.assertEqual(solve_binary(puzzle), [])

    def test_constant_one(self):
        puzzle = Puzzle("test", (1,), (16,), 100, 48)

        self.assertEqual(len(solve_binary(puzzle)), 4)

    def test_deterministic_output(self):
        puzzle = Puzzle("test", (3,), (10, 25, 100), 100, 48)

        self.assertEqual(
            solve_binary(puzzle),
            solve_binary(puzzle)
        )


if __name__ == "__main__":
    unittest.main()
