import argparse
import csv
import json
import time
from pathlib import Path

from elfopt.binary_solver import solve_binary
from elfopt.puzzles import load_puzzles
from elfopt.validator import (
    validate_program,
    validate_submission
)


def generate_submission(puzzles, output_path):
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

            program = solve_binary(puzzle)

            validate_program(puzzle, program)

            writer.writerow([
                puzzle.id,
                json.dumps(program, separators=(",", ":"))
            ])

            if index % 100 == 0 or index == len(puzzles):
                print(f"Processed {index}/{len(puzzles)} puzzles")

    # Validate the serialized file before making it final.
    result = validate_submission(puzzles, temporary_path)

    temporary_path.replace(output_path)

    result["algorithm"] = "binary_decomposition"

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

    args = parser.parse_args()

    puzzles = load_puzzles(args.puzzles)

    result = generate_submission(
        puzzles,
        args.output
    )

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

    if args.report:
        report_path = Path(args.report)

        report_path.parent.mkdir(
            parents=True, exist_ok=True
        )

        report_path.write_text(
            json.dumps(result, indent=4),
            encoding="utf-8"
        )

    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()
