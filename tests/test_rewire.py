"""Small, data-free integration tests of the compiled optimizer."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from elfopt.programs import read_programs, write_programs
from elfopt.puzzles import Puzzle

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("g++"), "requires GCC with OpenMP")
class NativeSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.work.cleanup)
        cls.engine = Path(cls.work.name) / ("rewire.exe" if sys.platform == "win32" else "rewire")
        subprocess.run(["g++", "-std=c++17", "-fopenmp", str(ROOT / "native/rewire.cpp"),
                        "-o", str(cls.engine)], check=True)

    def optimize(self, puzzle, program, expected):
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp) / "before.csv", Path(tmp) / "after.csv"
            data = Path(tmp) / "puzzles.csv"
            data.write_text('id,starting_values,targets,value_limit,registers\n'
                            f'{puzzle.id},"{list(puzzle.starting_values)}",'
                            f'"{list(puzzle.targets)}",{puzzle.value_limit},48\n',
                            encoding="utf-8")
            write_programs([puzzle], {puzzle.id: program}, source)
            subprocess.run([sys.executable, "-m", "scripts.optimize_submission",
                            "--engine", str(self.engine), "--puzzles", str(data),
                            "--input", str(source), "--output", str(output),
                            "--workers", "2", "--rounds", "1", "--depth", "4"],
                           cwd=ROOT, check=True, capture_output=True)
            result = read_programs([puzzle], output)
            self.assertEqual(len(result[puzzle.id]), expected)

    def test_joint_replacement(self):
        # Reusing 7 + 11 lets the two targets share one calculation.
        p = Puzzle("joint", (7, 11, 13, 17), (31, 35), 1000, 48)
        self.optimize(p, [["+", 0, 2, 4], ["+", 4, 1, 4],
                          ["+", 0, 3, 4], ["+", 4, 1, 4]], 3)

    def test_redundant_tail(self):
        p = Puzzle("tail", (3,), (9,), 100, 48)
        self.optimize(p, [["*", 0, 0, 1], ["+", 0, 1, 1]], 1)

    def test_single_op(self):
        p = Puzzle("one", (3,), (1,), 5, 48)
        self.optimize(p, [["/", 0, 0, 0]], 1)
