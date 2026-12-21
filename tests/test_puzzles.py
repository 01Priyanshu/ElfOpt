import tempfile
import unittest
from pathlib import Path

from elfopt.puzzles import Puzzle, load_puzzles


class TestPuzzle(unittest.TestCase):

    def test_valid_puzzle(self):
        puzzle = Puzzle(
            id="test_001",
            starting_values=(3, 5),
            targets=(10, 20),
            value_limit=100,
            registers=48
        )

        self.assertEqual(puzzle.id, "test_001")

    def test_invalid_register_count(self):
        with self.assertRaises(ValueError):
            Puzzle("test", (3,), (10,), 100, 49)

    def test_value_outside_limit(self):
        with self.assertRaises(ValueError):
            Puzzle("test", (3,), (101,), 100, 48)

    def test_empty_targets(self):
        with self.assertRaises(ValueError):
            Puzzle("test", (3,), (), 100, 48)

    def test_nonpositive_value(self):
        with self.assertRaises(ValueError):
            Puzzle("test", (0,), (10,), 100, 48)

    def test_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.csv"

            path.write_text(
                'id,starting_values,targets,value_limit,registers\n'
                'test_001,[3],[10],100,48\n'
                'test_001,[5],[20],100,48\n',
                encoding="utf-8"
            )

            with self.assertRaises(ValueError):
                load_puzzles(path)


if __name__ == "__main__":
    unittest.main()
