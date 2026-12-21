def find_direct_operation(
    registers: list[int | None],
    target: int
) -> tuple[str, int, int] | None:
    """Find an exact one-step arithmetic expression."""

    if target < 1:
        return None

    available = {
        value: index
        for index, value in enumerate(registers)
        if value is not None
    }

    for value, register in available.items():

        # Addition: a + b = target
        complement = target - value

        if complement in available:
            return "+", register, available[complement]

        # Subtraction: a - b = target
        larger = target + value

        if larger in available:
            return "-", available[larger], register

        # Multiplication: a * b = target
        if value > 1 and target % value == 0:

            quotient = target // value

            if quotient in available:
                return "*", register, available[quotient]

        # Exact division: a / b = target
        if value > 1:

            numerator = target * value

            if numerator in available:
                return "/", available[numerator], register

    return None
