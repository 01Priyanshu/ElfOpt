import csv
import json
import statistics
from collections import Counter
from pathlib import Path

from elfopt.puzzles import load_puzzles


def profile_dataset(path):
    puzzles = load_puzzles(path)

    target_counts = [len(p.targets) for p in puzzles]
    seed_counts = [len(p.starting_values) for p in puzzles]

    return {
        "puzzles": len(puzzles),
        "total_targets": sum(target_counts),
        "average_targets": round(statistics.mean(target_counts), 2),
        "min_targets": min(target_counts),
        "max_targets": max(target_counts),
        "average_starting_values": round(
            statistics.mean(seed_counts), 2
        ),
        "maximum_target": max(max(p.targets) for p in puzzles),
        "maximum_value_limit": max(p.value_limit for p in puzzles),
        "families": dict(
            Counter(p.family for p in puzzles if p.family)
        )
    }


def profile_sample_submission(path):
    csv.field_size_limit(131072)

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        lengths = [
            len(json.loads(row["program"]))
            for row in reader
        ]

    return {
        "programs": len(lengths),
        "total_instructions": sum(lengths),
        "average_instructions": round(statistics.mean(lengths), 2),
        "minimum_instructions": min(lengths),
        "maximum_instructions": max(lengths),
        "median_instructions": statistics.median(lengths)
    }


def main():
    report = {
        "scored_puzzles": profile_dataset("data/puzzles.csv"),
        "practice_puzzles": profile_dataset("data/practice_puzzles.csv"),
        "sample_submission": profile_sample_submission(
            "data/sample_submission.csv"
        )
    }

    Path("reports").mkdir(exist_ok=True)

    with open("reports/data_profile.json", "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()
