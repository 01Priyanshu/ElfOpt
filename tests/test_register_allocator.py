import unittest

from elfopt.puzzles import Puzzle
from elfopt.register_allocator import RegisterAllocator


class TestRegisterAllocator(unittest.TestCase):

    def setUp(self):
        self.puzzle = Puzzle(
            "test",
            (3, 5),
            (8,),
            100,
            48
        )

        self.allocator = RegisterAllocator(self.puzzle)

    def test_find_existing_value(self):
        self.assertEqual(self.allocator.find(3), 0)

    def test_find_missing_value(self):
        self.assertIsNone(self.allocator.find(99))

    def test_free_register_allocation(self):
        self.assertEqual(self.allocator.allocate(), 2)

    def test_emit_instruction(self):
        register = self.allocator.emit("+", 0, 1)

        self.assertEqual(
            self.allocator.calculator.registers[register],
            8
        )

        self.assertEqual(len(self.allocator.program), 1)

    def test_pinned_register_preserved(self):
        puzzle = Puzzle(
            "full",
            tuple(range(1, 49)),
            (50,),
            100,
            48
        )

        allocator = RegisterAllocator(puzzle)
        allocator.pin(0)

        for _ in range(60):
            allocator.emit("+", 0, 0)

        self.assertEqual(
            allocator.calculator.registers[0], 1
        )

    def test_lru_eviction(self):
        puzzle = Puzzle(
            "full",
            tuple(range(1, 49)),
            (50,),
            100,
            48
        )

        allocator = RegisterAllocator(puzzle)

        allocator.touch(0)
        allocator.touch(1)

        self.assertEqual(allocator.allocate(), 2)


if __name__ == "__main__":
    unittest.main()
