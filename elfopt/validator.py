import csv
import json
from pathlib import Path

from elfopt.calculator import Calculator, CalculatorError
from elfopt.puzzles import Puzzle


MAX_INSTRUCTIONS = 4096
MAX_PROGRAM_BYTES = 131072


def validate_program(
    puzzle: Puzzle,
    program: list,
    raw_cell: str | None = None
) -> int:
    """Validate a complete program and return its instruction count."""

    if not isinstance(program, list):
        raise ValueError("Program must be a JSON array")

    if len(program) > MAX_INSTRUCTIONS:
        raise ValueError("Program exceeds instruction limit")

    serialized = raw_cell if raw_cell is not None else json.dumps(
        program, separators=(",", ":")
    )

    if len(serialized.encode("utf-8")) > MAX_PROGRAM_BYTES:
        raise ValueError("Program exceeds UTF-8 byte limit")

    calculator = Calculator(puzzle)

    for index, instruction in enumerate(program):
        try:
            calculator.execute(instruction)

        except CalculatorError as error:
            raise ValueError(
                f"{puzzle.id}: instruction {index}: {error}"
            ) from error

    if not calculator.is_complete():
        raise ValueError(
            f"{puzzle.id}: missing targets "
            f"{sorted(calculator.missing_targets())}"
        )

    return calculator.instruction_count


def validate_submission(
    puzzles: list[Puzzle],
    submission_path: str | Path
) -> dict:
    """Validate the entire submission and calculate its score."""

    csv.field_size_limit(MAX_PROGRAM_BYTES)

    puzzle_map = {puzzle.id: puzzle for puzzle in puzzles}
    seen_ids = set()
    scores = []

    with open(submission_path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != ["id", "program"]:
            raise ValueError("Expected CSV columns: id, program")

        for row in reader:
            if None in row or row["program"] is None:
                raise ValueError("Malformed submission row")

            puzzle_id = row["id"]

            if puzzle_id not in puzzle_map:
                raise ValueError(f"Unknown puzzle: {puzzle_id}")

            if puzzle_id in seen_ids:
                raise ValueError(f"Duplicate ID: {puzzle_id}")

            program = json.loads(row["program"])

            score = validate_program(
                puzzle_map[puzzle_id],
                program,
                raw_cell=row["program"]
            )

            scores.append(score)
            seen_ids.add(puzzle_id)

    missing_ids = set(puzzle_map) - seen_ids

    if missing_ids:
        raise ValueError(
            f"Submission is missing {len(missing_ids)} puzzles"
        )

    return {
        "valid": True,
        "puzzles_validated": len(scores),
        "total_instructions": sum(scores),
        "maximum_instructions": max(scores),
        "minimum_instructions": min(scores)
    }
