"""Read, compare and atomically publish independently replayed programs."""
import csv
import json
import tempfile
from pathlib import Path

from elfopt.puzzles import Puzzle
from elfopt.validator import validate_program, validate_submission

Program = list[list[str | int]]
Programs = dict[str, Program]


def read_programs(puzzles: list[Puzzle], path: Path) -> Programs:
    validate_submission(puzzles, path)
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["id"]: json.loads(row["program"]) for row in csv.DictReader(stream)}


def shortest(puzzles: list[Puzzle], sources: list[Path]) -> Programs:
    """Choose the shortest valid program for each puzzle. First source wins ties."""
    if not sources:
        raise ValueError("At least one source is required")
    best = read_programs(puzzles, sources[0])
    for source in sources[1:]:
        for key, program in read_programs(puzzles, source).items():
            if len(program) < len(best[key]):
                best[key] = program
    return best


def write_programs(puzzles: list[Puzzle], programs: Programs, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Choose a new output filename: {output}")
    if {p.id for p in puzzles} != programs.keys():
        raise ValueError("Expected exactly one program per puzzle")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        draft = Path(folder) / "submission.csv"
        with draft.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "program"])
            for puzzle in puzzles:
                cell = json.dumps(programs[puzzle.id], separators=(",", ":"))
                writer.writerow([puzzle.id, cell])
        result = validate_submission(puzzles, draft)
        draft.replace(output)
    return result


def to_graph(puzzle: Puzzle, program: Program) -> list[tuple[str, int, int]]:
    """Replace register references by the values read before each write."""
    validate_program(puzzle, program)
    slots = list(puzzle.starting_values) + [0] * (48 - len(puzzle.starting_values))
    seen = set(puzzle.starting_values)
    graph = []
    for op, a, b, dest in program:
        x, y = slots[a], slots[b]
        value = {"+": x + y, "-": x - y, "*": x * y, "/": x // y}[op]
        if value not in seen:
            graph.append((op, x, y))
            seen.add(value)
        slots[dest] = value
    return graph


def schedule(puzzle: Puzzle, graph: list[tuple[str, int, int]]) -> Program | None:
    """Assign slots at last use. Return None if a graph needs more than 48."""
    last, ops = {}, []
    for i, (op, x, y) in enumerate(graph):
        if min(x, y) <= 0 or op not in {"+", "-", "*", "/"} or (op == "/" and x % y):
            raise ValueError("Invalid graph operation")
        value = {"+": x + y, "-": x - y, "*": x * y, "/": x // y}[op]
        if not 1 <= value <= puzzle.value_limit:
            raise ValueError("Graph exceeds value limits")
        last[x] = last[y] = i
        ops.append((op, x, y, value))

    live = {x: i for i, x in enumerate(puzzle.starting_values) if x in last}
    free = [i for i in reversed(range(48)) if i not in live.values()]
    code = []
    for i, (op, x, y, value) in enumerate(ops):
        if x not in live or y not in live:
            raise ValueError("Use before definition")
        a, b = live[x], live[y]
        if last[x] == i:
            free.append(live.pop(x))
        if x != y and last[y] == i:
            free.append(live.pop(y))
        if not free:
            return None
        dest = free[-1]
        if last.get(value, -1) > i:
            if value in live:
                raise ValueError("Duplicate live definition")
            live[value] = free.pop()
        code.append([op, a, b, dest])
    validate_program(puzzle, code)
    return code
