from elfopt.puzzles import Puzzle
from elfopt.register_allocator import RegisterAllocator
from elfopt.arithmetic import find_direct_operation


def to_radix_digits(number: int, base: int) -> list[int]:
    """Convert a positive integer to arbitrary-base digits."""

    if number < 1:
        raise ValueError("Number must be positive")

    if base < 2:
        raise ValueError("Base must be at least 2")

    digits = []

    while number:
        number, remainder = divmod(number, base)
        digits.append(remainder)

    return digits[::-1]


def solve_radix(
    puzzle: Puzzle,
    base: int = 16,
    shortcuts: bool = False
) -> list:
    """Construct targets using radix and arithmetic shortcuts."""

    if not 2 <= base <= 40:
        raise ValueError("Base must be between 2 and 40")

    allocator = RegisterAllocator(puzzle)
    calculator = allocator.calculator

    if calculator.is_complete():
        return allocator.program

    # Resolve immediately reachable targets before
    # creating radix constants.
    if shortcuts:

        while not calculator.is_complete():

            found = False

            for target in sorted(calculator.missing_targets()):

                operation = find_direct_operation(
                    calculator.registers,
                    target
                )

                if operation is not None:
                    allocator.emit(*operation)
                    found = True
                    break

            if not found:
                break

    if calculator.is_complete():
        return allocator.program

    base = min(base, puzzle.value_limit)

    one_register = allocator.find(1)

    if one_register is None:
        one_register = allocator.emit("/", 0, 0)

    allocator.pin(one_register)

    if calculator.is_complete():
        return allocator.program

    constants = {1: one_register}

    # Precompute reusable constants.
    for value in range(2, base + 1):

        register = allocator.find(value)

        if register is None:
            register = allocator.emit(
                "+",
                constants[value - 1],
                one_register
            )

        allocator.pin(register)
        constants[value] = register

        if calculator.is_complete():
            return allocator.program

    for target in sorted(puzzle.targets):

        if target in calculator.generated_values:
            continue

        # Attempt a direct arithmetic expression.
        if shortcuts:

            operation = find_direct_operation(
                calculator.registers,
                target
            )

            if operation is not None:
                allocator.emit(*operation)
                continue

        digits = to_radix_digits(target, base)

        accumulator = constants[digits[0]]
        current_value = digits[0]

        for digit in digits[1:]:

            next_value = current_value * base + digit

            # Reuse an existing intermediate.
            existing = allocator.find(next_value)

            if existing is not None:
                accumulator = existing
                current_value = next_value
                continue

            # Find an alternative one-step expression.
            if shortcuts:

                operation = find_direct_operation(
                    calculator.registers,
                    next_value
                )

                if operation is not None:
                    accumulator = allocator.emit(*operation)
                    current_value = next_value
                    continue

            multiplied_value = current_value * base

            multiplied_register = allocator.find(
                multiplied_value
            )

            if multiplied_register is None:
                multiplied_register = allocator.emit(
                    "*",
                    accumulator,
                    constants[base]
                )

            accumulator = multiplied_register

            if digit != 0:
                accumulator = allocator.emit(
                    "+",
                    accumulator,
                    constants[digit]
                )

            current_value = next_value

        if calculator.is_complete():
            break

    if not calculator.is_complete():
        raise RuntimeError(
            f"Radix solver failed for {puzzle.id}"
        )

    return allocator.program
