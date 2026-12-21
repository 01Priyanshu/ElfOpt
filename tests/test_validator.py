import unittest

from elfopt.puzzles import Puzzle
from elfopt.validator import validate_program


class TestValidator(unittest.TestCase):

    def setUp(self):
        self.puzzle = Puzzle(
            id="test_001",
            starting_values=(3, 5),
            targets=(8, 15),
            value_limit=100,
            registers=48
        )

    def test_valid_program(self):
        program = [
            ["+", 0, 1, 2],
            ["*", 0, 1, 3]
        ]

        self.assertEqual(
            validate_program(self.puzzle, program),
            2
        )

    def test_missing_target(self):
        with self.assertRaises(ValueError):
            validate_program(
                self.puzzle,
                [["+", 0, 1, 2]]
            )

    def test_instruction_limit(self):
        program = [["+", 0, 1, 2]] * 4097

        with self.assertRaises(ValueError):
            validate_program(self.puzzle, program)

    def test_invalid_instruction(self):
        with self.assertRaises(ValueError):
            validate_program(
                self.puzzle,
                [["/", 1, 0, 2]]
            )

    def test_covered_target_overwritten(self):
        program = [
            ["+", 0, 1, 2],
            ["*", 0, 1, 2]
        ]

        self.assertEqual(
            validate_program(self.puzzle, program),
            2
        )

    def test_program_byte_limit(self):
        with self.assertRaises(ValueError):
            validate_program(
                self.puzzle,
                [],
                raw_cell=" " * 131073
            )


if __name__ == "__main__":
    unittest.main()

