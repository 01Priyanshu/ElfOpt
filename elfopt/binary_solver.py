from elfopt.calculator import Calculator
from elfopt.puzzles import Puzzle


def solve_binary(puzzle: Puzzle) -> list:
    """Generate an arithmetic program using binary decomposition."""

    calculator = Calculator(puzzle)
    program = []

    def emit(operator, source_a, source_b, destination):
        instruction = [
            operator, source_a, source_b, destination
        ]

        calculator.execute(instruction)
        program.append(instruction)

    if calculator.is_complete():
        return program

    # Locate or generate the constant 1.
    if 1 in calculator.registers:
        one_register = calculator.registers.index(1)

    else:
        one_register = puzzle.registers - 1
        emit("/", 0, 0, one_register)

    # Reserve a separate working register.
    work_register = puzzle.registers - 1

    if work_register == one_register:
        work_register -= 1

    # Build targets in increasing order.
    for target in sorted(puzzle.targets):

        if target in calculator.generated_values:
            continue

        binary_digits = bin(target)[2:]

        # The leading binary digit is always 1.
        accumulator_register = one_register

        for digit in binary_digits[1:]:

            # Double the accumulator.
            emit(
                "+",
                accumulator_register,
                accumulator_register,
                work_register
            )

            accumulator_register = work_register

            # Add one when the current bit is set.
            if digit == "1":
                emit(
                    "+",
                    accumulator_register,
                    one_register,
                    work_register
                )

        if calculator.is_complete():
            break

    if not calculator.is_complete():
        raise RuntimeError(
            f"Binary solver failed for {puzzle.id}"
        )

    return program
