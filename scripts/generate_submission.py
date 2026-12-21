import argparse
import csv
import json
import time
from functools import partial
from pathlib import Path

from elfopt.binary_solver import solve_binary
from elfopt.radix_solver import solve_radix
from elfopt.portfolio import (
    solve_portfolio,
    solve_smart_portfolio,
    DEFAULT_BASES
)
from elfopt.puzzles import load_puzzles
from elfopt.validator import (
    validate_program,
    validate_submission
)


def generate_submission(
    puzzles, output_path, solver=solve_binary
):
    """Generate, validate and save arithmetic programs."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = output_path.with_suffix(".tmp")
    start_time = time.perf_counter()

    with temporary_path.open(
        "w", encoding="utf-8", newline=""
    ) as file:

        writer = csv.writer(file)
        writer.writerow(["id", "program"])

        for index, puzzle in enumerate(puzzles, start=1):

            program = solver(puzzle)

            validate_program(puzzle, program)

            writer.writerow([
                puzzle.id,
                json.dumps(program, separators=(",", ":"))
            ])

            if index % 100 == 0 or index == len(puzzles):
                print(
                    f"Processed {index}/{len(puzzles)} puzzles"
                )

    # Independently validate the serialized submission.
    result = validate_submission(puzzles, temporary_path)

    # Finalize only after successful validation.
    temporary_path.replace(output_path)

    result["elapsed_seconds"] = round(
        time.perf_counter() - start_time, 3
    )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Generate an ElfOpt competition submission"
    )

    parser.add_argument("--puzzles", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--baseline")
    parser.add_argument("--report")

    parser.add_argument(
        "--algorithm",
        choices=[
            "binary",
            "radix",
            "portfolio",
            "smart"
        ],
        default="binary"
    )

    parser.add_argument(
        "--base",
        type=int,
        default=16
    )

    args = parser.parse_args()

    puzzles = load_puzzles(args.puzzles)

    # Select the optimization algorithm.
    if args.algorithm == "radix":

        if not 2 <= args.base <= 40:
            parser.error(
                "Radix base must be between 2 and 40"
            )

        solver = partial(
            solve_radix,
            base=args.base
        )

    elif args.algorithm == "portfolio":

        solver = solve_portfolio

    elif args.algorithm == "smart":

        solver = solve_smart_portfolio

    else:

        solver = solve_binary

    # Generate and validate the submission.
    result = generate_submission(
        puzzles,
        args.output,
        solver=solver
    )

    result["algorithm"] = args.algorithm

    # Record algorithm-specific metadata.
    if args.algorithm == "radix":
        result["base"] = args.base

    if args.algorithm == "portfolio":
        result["candidate_bases"] = list(DEFAULT_BASES)

        result["candidates_per_puzzle"] = (
            len(DEFAULT_BASES) + 1
        )

    if args.algorithm == "smart":
        result["candidate_bases"] = list(DEFAULT_BASES)

        result["candidates_per_puzzle"] = (
            2 * len(DEFAULT_BASES) + 1
        )

    # Compare against the baseline submission.
    if args.baseline:

        baseline = validate_submission(
            puzzles,
            args.baseline
        )

        baseline_score = baseline["total_instructions"]
        current_score = result["total_instructions"]

        result["baseline_instructions"] = baseline_score

        result["instructions_saved"] = (
            baseline_score - current_score
        )

        result["reduction_percentage"] = round(
            100 * (baseline_score - current_score)
            / baseline_score,
            4
        ) if baseline_score else 0

    # Save the benchmark report.
    if args.report:

        report_path = Path(args.report)

        report_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        report_path.write_text(
            json.dumps(result, indent=4),
            encoding="utf-8"
        )

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()
