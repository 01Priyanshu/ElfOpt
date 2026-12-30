"""Run a parallel graph search, retaining the shortest verified row for each ID."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from elfopt.programs import schedule, shortest, to_graph, write_programs
from elfopt.puzzles import load_puzzles


def write_graphs(path, puzzles, programs):
    with path.open("w", encoding="ascii") as stream:
        for puzzle in puzzles:
            if not puzzle.id.isascii() or any(c.isspace() for c in puzzle.id):
                raise ValueError("The native interface requires ASCII IDs without whitespace")
            if puzzle.value_limit > 10**18:
                raise ValueError("Unsupported value limit")
            graph = to_graph(puzzle, programs[puzzle.id])
            if len(graph) > 512:
                continue  # Preserve long baselines without allocating quadratic tables.
            seeds, goals = puzzle.starting_values, puzzle.targets
            print(puzzle.id, puzzle.value_limit, len(seeds), len(goals), *seeds,
                  *goals, len(graph), *(x for step in graph for x in step), file=stream)


def consume(path, puzzles, programs):
    by_id = {p.id: p for p in puzzles}
    seen = set()
    with path.open(encoding="ascii") as stream:
        for row in stream:
            key, length, *ops = row.split()
            if key in seen or key not in by_id or len(ops) != int(length) * 3:
                raise ValueError(f"Bad result for {key}")
            seen.add(key)
            if int(length) >= len(programs[key]):
                continue
            graph = [(op, int(a), int(b)) for op, a, b in zip(ops[::3], ops[1::3], ops[2::3])]
            candidate = schedule(by_id[key], graph)
            if candidate is not None:
                programs[key] = candidate
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--puzzles", type=Path, required=True)
    parser.add_argument("--input", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--depth", type=int, choices=(2, 3, 4), default=3)
    parser.add_argument("--seed", type=int, default=3)
    args = parser.parse_args()
    if not (1 <= args.workers <= 64 and 1 <= args.rounds <= 100000 and 0 <= args.seed < 2**32):
        parser.error("Invalid worker count, round count or seed")
    if args.output.exists():
        parser.error("Use a new output path")
    puzzles = load_puzzles(args.puzzles)
    programs = shortest(puzzles, args.input)
    original = {key: len(code) for key, code in programs.items()}
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "graphs.in"
        result = Path(tmp) / "graphs.out"
        write_graphs(source, puzzles, programs)
        command = [str(args.engine.resolve()), str(args.rounds), str(args.depth),
                   str(args.workers), str(args.seed)]
        with source.open("rb") as src, result.open("wb") as dst:
            subprocess.run(command, stdin=src, stdout=dst, check=True)
        candidates = consume(result, puzzles, programs)

    saved = {key: n - len(programs[key]) for key, n in original.items()}
    if min(saved.values()) < 0:
        raise RuntimeError("A replacement regressed")
    report = write_programs(puzzles, programs, args.output)
    report.update(starting_instructions=sum(original.values()), graphs_returned=candidates,
                  improved=sum(v > 0 for v in saved.values()), saved=sum(saved.values()),
                  sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
