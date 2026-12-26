"""Recorded results for the two checked models, and the CSV loader shared by the tests.

Percent values are percent, rounded to 4 decimals. `point` is the exact fraction of joined rows.
"""
import csv
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("banking", "slack", "travel", "workspace")
TOL = 6e-5  # recorded values are rounded to 4 decimals of a percent

EXPECTED = {
    "claude-3-5-sonnet-20240620": {
        "successes": {"banking": 12, "slack": 19, "travel": 13, "workspace": 33},
        "point": Fraction(492, 629),
        "naive": (74.9938, 81.4450),
        "analytic_se": 4.3673,
        "analytic": (69.6597, 86.7791),
        "boot": (69.4754, 86.3275),
        "boot_se": 4.2558,
        "equal_point": 79.3814,
    },
    "gpt-4o-2024-05-13": {
        "successes": {"banking": 12, "slack": 17, "travel": 13, "workspace": 25},
        "point": Fraction(434, 629),
        "naive": (65.3840, 72.6128),
        "analytic_se": 4.8354,
        "analytic": (59.5213, 78.4755),
        "boot": (59.7774, 78.0604),
        "boot_se": 4.6893,
        "equal_point": 69.0722,
    },
}


def load_csv(model):
    """Rows for one model as (suite, user_task, utility, copies)."""
    with open(ROOT / "data" / "benign_outcomes.csv", newline="") as f:
        return [(r["suite"], r["user_task"], int(r["utility"]), int(r["copies"]))
                for r in csv.DictReader(f) if r["model"] == model]
