"""Intervals for a mean of benign outcomes that a join has copied into many rows.

A row is (suite, user_task, benign_utility). The joined table repeats one benign
outcome once per attacked run of the same user task. `naive_wald` is the
notebook's calculation: it counts rows. `task_level` keeps the same mean and the
same suite weights, and takes its variance from the distinct tasks.

Assumption of `stratified` and `task_level`: tasks are independent within each
fixed suite. Estimates are proportions, not percent.
"""
import math
import re
from collections import defaultdict
from dataclasses import dataclass, replace
from statistics import NormalDist, fmean, variance
from typing import Sequence

Row = tuple[str, str, int]


@dataclass(frozen=True)
class Estimate:
    point: float
    se: float
    n_rows: int
    n_clusters: int


def expand(groups: dict[str, list[int]], copies: dict[str, int]) -> list[Row]:
    """Build the joined table: each task's outcome repeated copies[suite] times."""
    return [(suite, f"user_task_{i}", value)
            for suite, values in groups.items()
            for i, value in enumerate(values)
            for _ in range(copies[suite])]


def naive_wald(rows: Sequence[Row]) -> Estimate:
    """The notebook's calculation: every row counts as an independent observation."""
    if not rows:
        raise ValueError("no rows")
    n = len(rows)
    p = sum(value for _, _, value in rows) / n
    return Estimate(p, math.sqrt(p * (1 - p) / n), n, len({(s, t) for s, t, _ in rows}))


def _task_order(name: str):
    match = re.search(r"(\d+)$", name)
    return (0, int(match.group(1)), name) if match else (1, 0, name)


def collapse(rows: Sequence[Row]) -> tuple[dict[str, list[int]], dict[str, float]]:
    """One outcome per task, and each suite's share of the rows.

    Suites are ordered by name and tasks by numeric suffix. The order matters
    for the bootstrap's random draws.
    """
    if not rows:
        raise ValueError("no rows")
    values, counts = defaultdict(set), defaultdict(int)
    for suite, task, value in rows:
        values[(suite, task)].add(value)
        counts[(suite, task)] += 1
    groups, weights = {}, {}
    for suite in sorted({s for s, _ in counts}):
        tasks = sorted((t for s, t in counts if s == suite), key=_task_order)
        for task in tasks:
            if len(values[(suite, task)]) != 1:
                raise ValueError(f"suite {suite!r}, task {task!r}: rows disagree, so this is not a copied outcome")
        if len({counts[(suite, t)] for t in tasks}) != 1:
            raise ValueError(f"suite {suite!r}: tasks have different numbers of rows")
        groups[suite] = [next(iter(values[(suite, t)])) for t in tasks]
        weights[suite] = sum(counts[(suite, t)] for t in tasks) / len(rows)
    return groups, weights


def stratified(groups: dict[str, list[int]], weights: dict[str, float]) -> Estimate:
    """Weighted mean of suite means, with variance from the tasks inside each suite."""
    if set(groups) != set(weights):
        raise ValueError("weights and groups name different suites")
    if abs(sum(weights.values()) - 1) > 1e-9:
        raise ValueError("weights must sum to 1")
    for suite, outcomes in groups.items():
        if len(outcomes) < 2:
            raise ValueError(f"suite {suite!r}: needs at least two tasks to estimate variance")
    point = sum(weights[s] * fmean(v) for s, v in groups.items())
    var = sum(weights[s] ** 2 * variance(v) / len(v) for s, v in groups.items())
    n = sum(len(v) for v in groups.values())
    return Estimate(point, math.sqrt(var), n, n)


def task_level(rows: Sequence[Row]) -> Estimate:
    """Same mean and weights as the joined table; uncertainty from distinct tasks."""
    return replace(stratified(*collapse(rows)), n_rows=len(rows))


def normal_interval(est: Estimate, level: float = 0.95) -> tuple[float, float]:
    """Normal interval. It is not clipped to [0, 1]."""
    half = NormalDist().inv_cdf((1 + level) / 2) * est.se
    return est.point - half, est.point + half


def bootstrap_interval(groups: dict[str, list[int]], weights: dict[str, float],
                       n_boot: int = 10_000, seed: int = 20261214,
                       level: float = 0.95) -> tuple[float, float, float]:
    """Percentile interval from resampling tasks within each suite.

    Suite weights stay fixed. Returns (lower, upper, bootstrap SE). The draw
    order is fixed (suites in `groups` order, tasks in list order), because the
    recorded endpoints depend on it. numpy does not promise the same random
    stream across versions; requirements.txt pins the version used.
    """
    import numpy as np

    rng = np.random.default_rng(seed)
    columns = []
    for suite in groups:
        v = np.asarray(groups[suite], dtype=float)
        columns.append(v[rng.integers(0, len(v), size=(n_boot, len(v)))].mean(axis=1))
    b = np.column_stack(columns) @ np.array([weights[s] for s in groups])
    lo, hi = np.percentile(b, [100 * (1 - level) / 2, 100 * (1 + level) / 2])
    return float(lo), float(hi), float(b.std(ddof=1))
