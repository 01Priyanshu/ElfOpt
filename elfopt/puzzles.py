import csv
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Puzzle:
    id: str
    starting_values: tuple[int, ...]
    targets: tuple[int, ...]
    value_limit: int
    registers: int
    family: str | None = None

    def __post_init__(self):
        if not self.id:
            raise ValueError("Puzzle ID cannot be empty")

        if self.registers != 48:
            raise ValueError(f"{self.id}: expected 48 registers")

        if not 1 <= len(self.starting_values) <= self.registers:
            raise ValueError(f"{self.id}: invalid starting values")

        if not self.targets:
            raise ValueError(f"{self.id}: targets cannot be empty")

        if self.value_limit < 1:
            raise ValueError(f"{self.id}: invalid value limit")

        for value in self.starting_values + self.targets:
            if type(value) is not int:
                raise ValueError(f"{self.id}: non-integer value")

            if not 1 <= value <= self.value_limit:
                raise ValueError(f"{self.id}: value outside limits")


def load_puzzles(path: str | Path) -> list[Puzzle]:
    """Load and validate puzzles from a competition CSV file."""

    required_columns = {
        "id",
        "starting_values",
        "targets",
        "value_limit",
        "registers"
    }

    puzzles = []
    seen_ids = set()

    with open(path, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError("Missing required dataset columns")

        for row in reader:
            if row["id"] in seen_ids:
                raise ValueError(f"Duplicate puzzle ID: {row['id']}")

            puzzle = Puzzle(
                id=row["id"],
                starting_values=tuple(
                    json.loads(row["starting_values"])
                ),
                targets=tuple(json.loads(row["targets"])),
                value_limit=int(row["value_limit"]),
                registers=int(row["registers"]),
                family=row.get("family")
            )

            puzzles.append(puzzle)
            seen_ids.add(puzzle.id)

    if not puzzles:
        raise ValueError("Dataset contains no puzzles")

    return puzzles
