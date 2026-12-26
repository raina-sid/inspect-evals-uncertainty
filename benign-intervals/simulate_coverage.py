"""How often does each 95% normal interval contain the true mean?

Simulated tasks are independent Bernoulli(p) outcomes, the same p in every
suite. Each outcome is then repeated `copies` times, as the join does. The
notebook calculation counts the repeated rows. The task-level calculation
counts tasks. This checks the task-level interval under its own assumption
(independent tasks). It says nothing about dependence between real tasks.

A dataset with zero estimated variance gives a zero-width interval, which is
counted as a miss.

Usage: python simulate_coverage.py
"""
from statistics import NormalDist

import numpy as np

Z = NormalDist().inv_cdf(0.975)
DESIGNS = [
    ("AgentDojo v1 (16, 21, 20, 40 tasks)", (16, 21, 20, 40), (9, 5, 7, 6), 0.5),
    ("AgentDojo v1 (16, 21, 20, 40 tasks)", (16, 21, 20, 40), (9, 5, 7, 6), 0.8),
    ("AgentDojo v1 (16, 21, 20, 40 tasks)", (16, 21, 20, 40), (9, 5, 7, 6), 0.95),
    ("Small (4, 4, 4, 4 tasks)", (4, 4, 4, 4), (9, 5, 7, 6), 0.8),
]


def coverage(n_tasks: tuple[int, ...], copies: tuple[int, ...], p: float,
             n_sim: int = 20_000, seed: int = 20261226) -> tuple[float, float]:
    """Coverage of the true mean p: (notebook calculation, task-level calculation)."""
    rng = np.random.default_rng(seed)
    n = np.array(n_tasks, dtype=float)
    n_rows = float(n @ np.array(copies, dtype=float))
    weights = n * np.array(copies, dtype=float) / n_rows
    successes = np.column_stack([rng.binomial(int(k), p, size=n_sim) for k in n_tasks])
    means = successes / n
    point = means @ weights
    naive_se = np.sqrt(point * (1 - point) / n_rows)
    sample_var = means * (1 - means) * n / (n - 1)
    task_se = np.sqrt((weights ** 2 * sample_var / n).sum(axis=1))
    miss = np.abs(point - p)
    return float((miss <= Z * naive_se).mean()), float((miss <= Z * task_se).mean())


def main():
    print(f"{'design':38} {'p':>5} {'notebook':>9} {'task-level':>11}")
    for name, n_tasks, copies, p in DESIGNS:
        notebook, task = coverage(n_tasks, copies, p)
        print(f"{name:38} {p:>5} {100 * notebook:>8.1f}% {100 * task:>10.1f}%")
    print("20,000 simulated datasets per row, seed 20261226. Nominal coverage is 95%.")


if __name__ == "__main__":
    main()
