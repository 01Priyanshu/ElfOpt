import argparse
import json

from elfopt.puzzles import load_puzzles
from elfopt.validator import validate_submission


def main():
    parser = argparse.ArgumentParser(
        description="Validate an ElfOpt competition submission"
    )

    parser.add_argument("--puzzles", required=True)
    parser.add_argument("--submission", required=True)

    args = parser.parse_args()

    puzzles = load_puzzles(args.puzzles)

    report = validate_submission(
        puzzles,
        args.submission
    )

    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()
