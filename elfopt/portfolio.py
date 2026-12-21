from dataclasses import dataclass

from elfopt.binary_solver import solve_binary
from elfopt.radix_solver import solve_radix
from elfopt.puzzles import Puzzle
from elfopt.validator import validate_program


DEFAULT_BASES = (4, 8, 12, 16, 24, 32, 36, 40)


@dataclass(frozen=True)
class PortfolioResult:
    puzzle_id: str
    strategy: str
    program: list
    instructions: int
    candidates_evaluated: int


def select_best_program(
    puzzle: Puzzle,
    bases: tuple[int, ...] = DEFAULT_BASES
) -> PortfolioResult:
    """Evaluate candidate strategies and select the shortest."""

    candidates = []

    binary_program = solve_binary(puzzle)

    binary_score = validate_program(
        puzzle,
        binary_program
    )

    candidates.append((
        "binary",
        binary_program,
        binary_score
    ))

    for base in bases:

        program = solve_radix(puzzle, base)

        score = validate_program(
            puzzle,
            program
        )

        candidates.append((
            f"radix_{base}",
            program,
            score
        ))

    best_strategy, best_program, best_score = min(
        candidates,
        key=lambda candidate: candidate[2]
    )

    return PortfolioResult(
        puzzle_id=puzzle.id,
        strategy=best_strategy,
        program=best_program,
        instructions=best_score,
        candidates_evaluated=len(candidates)
    )


def solve_portfolio(puzzle: Puzzle) -> list:
    """Return the shortest validated candidate program."""

    return select_best_program(puzzle).program
