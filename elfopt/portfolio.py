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
    bases: tuple[int, ...] = DEFAULT_BASES,
    include_shortcuts: bool = False
) -> PortfolioResult:

    candidates = []

    def evaluate(strategy, program):

        score = validate_program(
            puzzle,
            program
        )

        candidates.append((
            strategy,
            program,
            score
        ))

    evaluate("binary", solve_binary(puzzle))

    for base in bases:

        evaluate(
            f"radix_{base}",
            solve_radix(puzzle, base)
        )

        if include_shortcuts:

            evaluate(
                f"radix_{base}_smart",
                solve_radix(
                    puzzle,
                    base,
                    shortcuts=True
                )
            )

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
    return select_best_program(puzzle).program


def solve_smart_portfolio(puzzle: Puzzle) -> list:
    return select_best_program(
        puzzle,
        include_shortcuts=True
    ).program
