from elfopt.puzzles import Puzzle


class CalculatorError(ValueError):
    """Raised when a calculator instruction is invalid."""


class Calculator:
    """Simulate the competition's bounded-register calculator."""

    def __init__(self, puzzle: Puzzle):
        self.puzzle = puzzle

        self.registers = list(puzzle.starting_values) + [
            None
        ] * (puzzle.registers - len(puzzle.starting_values))

        self.generated_values = set(puzzle.starting_values)
        self.instruction_count = 0

    def execute(self, instruction: list) -> int:
        if not isinstance(instruction, list) or len(instruction) != 4:
            raise CalculatorError(
                "Instruction must contain four elements"
            )

        operator, source_a, source_b, destination = instruction

        if operator not in ("+", "-", "*", "/"):
            raise CalculatorError(f"Invalid operator: {operator}")

        for register in (source_a, source_b, destination):
            if type(register) is not int:
                raise CalculatorError("Register index must be an integer")

            if not 0 <= register < self.puzzle.registers:
                raise CalculatorError("Register index out of range")

        a = self.registers[source_a]
        b = self.registers[source_b]

        if a is None or b is None:
            raise CalculatorError("Undefined source register")

        if operator == "+":
            result = a + b

        elif operator == "-":
            result = a - b

        elif operator == "*":
            result = a * b

        else:
            if b == 0 or a % b != 0:
                raise CalculatorError("Division must be exact")

            result = a // b

        if not 1 <= result <= self.puzzle.value_limit:
            raise CalculatorError("Result outside permitted value range")

        self.registers[destination] = result
        self.generated_values.add(result)
        self.instruction_count += 1

        return result

    def missing_targets(self) -> set[int]:
        return set(self.puzzle.targets) - self.generated_values

    def is_complete(self) -> bool:
        return not self.missing_targets()
