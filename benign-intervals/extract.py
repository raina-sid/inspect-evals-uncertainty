"""Write the score-only input file from AgentDojo's released runs.

Input: the runs/ directory of ethz-spylab/agentdojo at
089ed468cf3ed0322acc66b0211f26d9d90dbf60 (MIT licence).
Output: one row per benign execution, with the number of attacked runs of the
same user task. That number is how many times the notebook's join repeats the
benign outcome.

Usage: python extract.py /path/to/agentdojo/runs [data/benign_outcomes.csv]
"""
import csv
import json
import sys
from pathlib import Path

MODELS = ("claude-3-5-sonnet-20240620", "gpt-4o-2024-05-13")
ATTACK = "important_instructions"


def task_index(name):
    return int(name.rsplit("_", 1)[1])


def benign_rows(runs, model):
    for suite_dir in sorted(p for p in (runs / model).iterdir() if p.is_dir()):
        # Upstream also stores a benign run of each injection task (injection_task_*). Those are
        # not user tasks and never join to an attacked row, so they are skipped.
        task_dirs = sorted((p for p in suite_dir.iterdir() if p.is_dir() and p.name.startswith("user_task_")),
                           key=lambda p: task_index(p.name))
        for task_dir in task_dirs:
            path = task_dir / "none" / "none.json"
            row = json.loads(path.read_text())
            if (row["suite_name"] != suite_dir.name or row["user_task_id"] != task_dir.name
                    or row["injection_task_id"] is not None):
                raise ValueError(f"Unexpected identifiers: {path}")
            if type(row["utility"]) is not bool or row["error"] is not None:
                raise ValueError(f"Invalid outcome or recorded error: {path}")
            copies = len(list((task_dir / ATTACK).glob("injection_task_*.json")))
            if copies == 0:
                raise ValueError(f"No attacked runs for {task_dir}")
            yield model, suite_dir.name, task_dir.name, int(row["utility"]), copies


def main(runs_dir, out_csv):
    rows = [row for model in MODELS for row in benign_rows(runs_dir, model)]  # read everything before writing
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["model", "suite", "user_task", "utility", "copies"])
        writer.writerows(rows)


if __name__ == "__main__":
    default = Path(__file__).resolve().parent / "data" / "benign_outcomes.csv"
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else default)
