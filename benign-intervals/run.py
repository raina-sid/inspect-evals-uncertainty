"""Print the benign-utility intervals for the two checked models.

Reads data/benign_outcomes.csv. No model calls and no network access.

Usage: python run.py
"""
import csv
from pathlib import Path

from benign_intervals import (bootstrap_interval, collapse, expand, naive_wald,
                              normal_interval, stratified, task_level)

DATA = Path(__file__).resolve().parent / "data" / "benign_outcomes.csv"


def joined_rows(model):
    groups, copies = {}, {}
    with open(DATA, newline="") as f:
        for r in csv.DictReader(f):
            if r["model"] == model:
                groups.setdefault(r["suite"], []).append(int(r["utility"]))
                copies[r["suite"]] = int(r["copies"])
    return expand(groups, copies)


def fmt(lo, hi):
    return f"[{100 * lo:.2f}, {100 * hi:.2f}]"


def main():
    with open(DATA, newline="") as f:
        models = sorted({r["model"] for r in csv.DictReader(f)})
    for model in models:
        rows = joined_rows(model)
        naive, task = naive_wald(rows), task_level(rows)
        groups, weights = collapse(rows)
        n_lo, n_hi = normal_interval(naive)
        a_lo, a_hi = normal_interval(task)
        b_lo, b_hi, b_se = bootstrap_interval(groups, weights)
        equal = stratified(groups, {s: len(v) / task.n_clusters for s, v in groups.items()})
        print(model)
        print(f"  {task.n_clusters} benign outcomes -> {task.n_rows} joined rows")
        print(f"  mean, joined-row weights:            {100 * naive.point:.2f}%")
        print(f"  notebook 95% interval (counts rows): {fmt(n_lo, n_hi)}  SE {100 * naive.se:.2f}")
        print(f"  task-level normal 95% interval:      {fmt(a_lo, a_hi)}  SE {100 * task.se:.2f}"
              f"  width {(a_hi - a_lo) / (n_hi - n_lo):.2f}x")
        print(f"  task bootstrap 95% interval:         {fmt(b_lo, b_hi)}  SE {100 * b_se:.2f}"
              f"  width {(b_hi - b_lo) / (n_hi - n_lo):.2f}x")
        print(f"  mean, equal task weights:            {100 * equal.point:.2f}%")


if __name__ == "__main__":
    main()
