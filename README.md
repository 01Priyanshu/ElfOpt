# ElfOpt

A Python and C++17 optimizer for [Kaggle Santa 2026 – The Elf Calculator](https://www.kaggle.com/competitions/santa-2026). Every program must reach its targets using 48 registers and positive, bounded integers. Addition, subtraction, multiplication and exact division each cost one instruction. The score sums the lengths of 1,000 valid programs.

## Results

Lower is better. All local totals come from replaying complete CSV files against the scored puzzles.

| Program source | Instructions | Evidence |
| --- | ---: | --- |
| Competition sample | 1,490,379 | Local replay |
| Binary decomposition | 1,463,477 | [Report](reports/binary_scored.json) |
| Radix 40 | 371,853 | [Report](reports/radix40_scored.json) |
| Multi-radix portfolio | 366,549 | [Report](reports/portfolio_scored.json) |
| Arithmetic shortcuts | 356,478 | [Report](reports/smart_scored.json) |
| ElfOpt DAG checkpoint | 152,457 | Kaggle accepted and replayed locally |
| ElfOpt graph rewrites on that checkpoint | 151,888 | Local replay, 569 steps saved across 381 puzzles |
| Public Register Rewrites output | 123,823 | External baseline, replayed locally |
| Public Gap-Guided GPU Rebuild output | 123,573 | External baseline, replayed locally |

The native optimizer reduced the length of the independent ElfOpt checkpoint without making any puzzle worse. The same search saved **zero** instructions on the stronger public baseline. The two public totals belong to their respective authors. The strongest CSV was byte-identical to the supplied public output. No leaderboard rank is claimed.

## How it works

1. Generate candidate programs with a binary, radix, portfolio or smart solver. The smart solver also checks whether existing registers can produce a target directly.
2. Validate each input file in Python and keep the shortest program for each ID. Ties favor the first input file.
3. Translate register reads into integer operands. The native engine indexes arithmetic expressions and searches for cheaper ways to produce a value or share a helper between two branches. It rejects cyclic dependencies and tries to reduce peak register demand by reordering independent operations.
4. Assign registers when operands reach their last use. Replay the chosen programs again after writing the CSV. An unschedulable candidate leaves the original program intact.

The search is heuristic. A run that finds no improvement does not establish optimality.

## Local setup

Use Python 3.10 or later. Download the competition files from [Kaggle](https://www.kaggle.com/competitions/santa-2026/data) and place them under `data/`. The tests use synthetic inputs. The native tests require GCC with OpenMP and 128-bit integer support.

```sh
python -m unittest discover -s tests
python -m scripts.generate_submission --puzzles data/puzzles.csv --algorithm smart --output submission_smart.csv
python -m scripts.validate_submission --puzzles data/puzzles.csv --submission submission_smart.csv
```

To merge two existing files, use the following command with their paths. Each input must be a complete, valid CSV for the given puzzle file.

```sh
python -m scripts.merge_programs --puzzles data/puzzles.csv --output submission_merged.csv submission_a.csv submission_b.csv
```

## Reproduce the native benchmark

The 152,457 checkpoint is an input to this benchmark. Its original synthesis is separate from the smart generator. The repository excludes the private checkpoint, competition data and third-party outputs. The same commands can optimize any compatible CSV by changing the input paths. Use new output names for each run.

The following commands use GCC on Linux or WSL. On Windows, a 64-bit MinGW-w64 GCC build with OpenMP can use `build/rewire.exe` as the engine path.

```sh
python -c "from pathlib import Path; Path('build').mkdir(exist_ok=True)"
g++ -O3 -std=c++17 -fopenmp native/rewire.cpp -o build/rewire
python -m scripts.optimize_submission --engine build/rewire --input submission_elfopt_dag.csv --puzzles data/puzzles.csv --output submission_d3.csv --depth 3 --rounds 4 --workers 4 --seed 3
python -m scripts.optimize_submission --engine build/rewire --input submission_elfopt_dag.csv --puzzles data/puzzles.csv --output submission_d4.csv --depth 4 --rounds 4 --workers 8 --seed 3
python -m scripts.optimize_submission --engine build/rewire --input submission_d4.csv submission_d3.csv --puzzles data/puzzles.csv --output submission_final.csv --depth 3 --rounds 15 --workers 8 --seed 29
python -m scripts.validate_submission --puzzles data/puzzles.csv --submission submission_final.csv
```

Depth 2 checks direct and two-step alternatives. Depth 3 adds three-step expressions. Depth 4 also tests sharing a new value between two subgraphs on the first and last round. The optimizer skips graphs over 512 distinct instructions to bound memory. They remain eligible as unchanged fallback programs. Seeds are fixed per input row. Different C++ toolchains can make different choices in randomized search.

## Public comparisons and credits

- [Register Rewrites](https://www.kaggle.com/code/kalidenaiarys/santa-2026-register-rewrites-lb-123-823) by Kaliden Aiarys, version 53. The notebook credits Alex Chilton, Ertuğrul Özer and earlier public contributors.
- [Gap-Guided GPU Rebuild](https://www.kaggle.com/code/goodpjw2008/santa-2026-gap-guided-gpu-rebuild-lb-123-600) by goodpjw2008. The evaluated archive contained two files that tied on all 1,000 puzzles. Its credits include Siem Mebrahtu and Aryan Awasthi. The archived `submission.csv` SHA-256 was `5dd36968ca350b5e905c2db62056bec9c9d5b4dcb633921efd46d8aee5b07fa5`. Notebook titles and current versions can change.

The external notebooks document their upstream contributors. Use the competition rules and applicable licenses when using their outputs. This repository publishes the ElfOpt tools and aggregate comparisons only.
