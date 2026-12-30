import tempfile
import unittest
from pathlib import Path

from elfopt.programs import read_programs, schedule, shortest, to_graph, write_programs
from elfopt.puzzles import Puzzle
from elfopt.validator import validate_program


class ProgramTests(unittest.TestCase):
    toy = Puzzle("toy", (3,), (1, 2, 5, 8), 8, 48)
    program = [["/", 0, 0, 1], ["-", 0, 1, 1], ["+", 0, 1, 1], ["+", 0, 1, 0]]

    def test_in_place(self):
        graph = to_graph(self.toy, self.program)
        self.assertEqual(validate_program(self.toy, schedule(self.toy, graph)), 4)

    def test_invalid_division(self):
        with self.assertRaises(ValueError):
            schedule(self.toy, [("/", 3, 2)])

    def test_use_before_definition(self):
        with self.assertRaises(ValueError):
            schedule(self.toy, [("+", 3, 2)])

    def test_pressure(self):
        puzzle = Puzzle("full", tuple(range(1, 49)), (96,), 100, 48)
        graph = [("+", 48, 48)] + [("+", x, 1) for x in puzzle.starting_values]
        self.assertIsNone(schedule(puzzle, graph))

    def test_merge_and_protect_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.csv", Path(tmp) / "b.csv"
            write_programs([self.toy], {"toy": self.program + [["/", 0, 0, 0]]}, a)
            write_programs([self.toy], {"toy": self.program}, b)
            self.assertEqual(shortest([self.toy], [a, b]), read_programs([self.toy], b))
            with self.assertRaises(FileExistsError):
                write_programs([self.toy], {"toy": self.program}, a)

    def test_incomplete_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bad.csv"
            with self.assertRaises(ValueError):
                write_programs([self.toy], {"toy": []}, dest)
            self.assertFalse(dest.exists())
