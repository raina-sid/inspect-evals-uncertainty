"""Reproduce AgentDojo Table 3 benign intervals without models or dependencies.

Input: AgentDojo runs/ at 089ed468cf3ed0322acc66b0211f26d9d90dbf60.
Only reads the 97 benign records per model. Injection multiplicities reproduce
notebooks/analysis.ipynb's merge for the complete original 629-cell grid.
The alternative normal interval assumes independent tasks within fixed suites;
it preserves the merged score's suite weights. It is not a coverage guarantee.

Usage: python agentdojo-benign-repro.py /path/to/agentdojo/runs
"""
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist, variance

SUITES = {"banking": (16, 9), "slack": (21, 5),
          "travel": (20, 7), "workspace": (40, 6)}
MODELS = ("claude-3-5-sonnet-20240620", "gpt-4o-2024-05-13")
Z = NormalDist().inv_cdf(0.975)


def analyse(root, model):
    groups = []
    for suite, (n, copies) in SUITES.items():
        values = []
        for i in range(n):
            task = f"user_task_{i}"
            path = root / model / suite / task / "none" / "none.json"
            row = json.loads(path.read_text())
            if (row["suite_name"] != suite or row["user_task_id"] != task
                    or row["injection_task_id"] is not None):
                raise ValueError(f"Unexpected identifiers: {path}")
            if type(row["utility"]) is not bool or row["error"] is not None:
                raise ValueError(f"Invalid outcome or recorded error: {path}")
            values.append(int(row["utility"]))
        groups.append((values, copies))
    n_tasks = sum(len(v) for v, _ in groups)
    n_rows = sum(len(v) * k for v, k in groups)
    point = sum(sum(v) * k for v, k in groups) / n_rows
    # Notebook: statsmodels proportion_confint's default normal interval.
    naive_se = math.sqrt(point * (1 - point) / n_rows)
    # Stratified mean variance, retaining each suite's expanded-table weight.
    task_var = sum((len(v) * k / n_rows) ** 2 * variance(v) / len(v)
                   for v, k in groups)
    return n_tasks, n_rows, point, Z * naive_se, Z * math.sqrt(task_var)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for model in MODELS:
        n, rows, p, old, task = analyse(root, model)
        print(model)
        print(f"  {n} benign executions -> {rows} joined rows; mean={100*p:.4f}%")
        print(f"  Notebook normal 95% CI: [{100*(p-old):.4f}, {100*(p+old):.4f}]%")
        print(f"  Task-level normal 95% CI, same weights: "
              f"[{100*(p-task):.4f}, {100*(p+task):.4f}]%")
