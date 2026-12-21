from elfopt.calculator import Calculator
from elfopt.puzzles import Puzzle


class RegisterAllocator:
    """Manage bounded calculator memory using LRU eviction."""

    def __init__(self, puzzle: Puzzle):
        self.calculator = Calculator(puzzle)
        self.program = []

        self.pinned = set()
        self.clock = 0

        self.last_used = {
            index: -1
            for index in range(puzzle.registers)
        }

    def touch(self, register: int):
        """Update the last-access time of a register."""

        self.clock += 1
        self.last_used[register] = self.clock

    def find(self, value: int) -> int | None:
        """Locate a value already present in memory."""

        for register, stored in enumerate(
            self.calculator.registers
        ):
            if stored == value:
                self.touch(register)
                return register

        return None

    def pin(self, register: int):
        """Prevent a reusable constant from being overwritten."""

        if not 0 <= register < len(self.calculator.registers):
            raise ValueError("Invalid register")

        if self.calculator.registers[register] is None:
            raise ValueError("Cannot pin undefined register")

        self.pinned.add(register)

    def allocate(self) -> int:
        """Find a free register, or evict the least recently used."""

        for register, value in enumerate(
            self.calculator.registers
        ):
            if value is None:
                return register

        candidates = [
            register
            for register in self.last_used
            if register not in self.pinned
        ]

        if not candidates:
            raise RuntimeError("No available register")

        return min(
            candidates,
            key=lambda register: self.last_used[register]
        )

    def emit(self, operator, source_a, source_b) -> int:
        """Allocate a destination and execute an instruction."""

        instruction_sources = (source_a, source_b)

        for register in instruction_sources:
            if not 0 <= register < len(self.calculator.registers):
                raise ValueError("Invalid source register")

            self.touch(register)

        destination = self.allocate()

        instruction = [
            operator,
            source_a,
            source_b,
            destination
        ]

        self.calculator.execute(instruction)

        self.program.append(instruction)
        self.touch(destination)

        return destination
