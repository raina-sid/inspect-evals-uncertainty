"""How much do the bootstrap endpoints and the width ratio depend on the seed?

The recorded intervals use seed 20261214. This script repeats the bootstrap for
seeds 1 to 500 and reports the largest shift of an endpoint from the recorded
value, and the range of the width ratio (task bootstrap width / notebook width).
The task-level normal interval has no seed, so its ratio is shown for reference.

Usage: python seed_sensitivity.py
"""
from functools import lru_cache

from benign_intervals import (bootstrap_interval, collapse, naive_wald,
                              normal_interval, task_level)
from run import DATA, joined_rows

SEEDS = range(1, 501)


@lru_cache(maxsize=None)
def table():
    import csv

    with open(DATA, newline="") as f:
        models = sorted({r["model"] for r in csv.DictReader(f)})
    out = []
    for model in models:
        rows = joined_rows(model)
        groups, weights = collapse(rows)
        n_lo, n_hi = normal_interval(naive_wald(rows))
        a_lo, a_hi = normal_interval(task_level(rows))
        rec_lo, rec_hi, _ = bootstrap_interval(groups, weights)
        shifts, ratios = [], []
        for seed in SEEDS:
            lo, hi, _ = bootstrap_interval(groups, weights, seed=seed)
            shifts.append(100 * max(abs(lo - rec_lo), abs(hi - rec_hi)))
            ratios.append((hi - lo) / (n_hi - n_lo))
        out.append({"model": model,
                    "max_endpoint_shift": max(shifts),
                    "ratio_recorded": (rec_hi - rec_lo) / (n_hi - n_lo),
                    "ratio_min": min(ratios), "ratio_max": max(ratios),
                    "ratio_normal": (a_hi - a_lo) / (n_hi - n_lo)})
    return tuple(out)


def main():
    for row in table():
        print(row["model"])
        print(f"  largest endpoint shift from the recorded value: {row['max_endpoint_shift']:.2f} points")
        print(f"  width ratio at the recorded seed:               {row['ratio_recorded']:.2f}x")
        print(f"  width ratio across seeds:                       {row['ratio_min']:.2f}x to {row['ratio_max']:.2f}x")
        print(f"  width ratio, task-level normal interval:        {row['ratio_normal']:.2f}x")
    print(f"{len(SEEDS)} seeds, 10,000 resamples each.")


if __name__ == "__main__":
    main()
