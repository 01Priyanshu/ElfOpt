"""Choose per-puzzle winners from complete submissions and replay the output."""
import argparse
import json
from pathlib import Path

from elfopt.programs import shortest, write_programs
from elfopt.puzzles import load_puzzles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzles", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    puzzles = load_puzzles(args.puzzles)
    best = shortest(puzzles, args.sources)
    print(json.dumps(write_programs(puzzles, best, args.output), indent=2))


if __name__ == "__main__":
    main()
