import statistics

import pytest

from benign_intervals import bootstrap_interval, collapse
from expected import TOL


def test_pinned_endpoints(rows, exp):
    lo, hi, se = bootstrap_interval(*collapse(rows))
    assert (100 * lo, 100 * hi) == pytest.approx(exp["boot"], abs=TOL), \
        "numpy's random stream differs from the pinned version in requirements.txt"
    assert 100 * se == pytest.approx(exp["boot_se"], abs=TOL)


def test_other_seed_is_close(rows, exp):
    lo, hi, _ = bootstrap_interval(*collapse(rows), seed=1)
    assert abs(100 * lo - exp["boot"][0]) < 0.5
    assert abs(100 * hi - exp["boot"][1]) < 0.5


def test_same_seed_is_identical(rows):
    assert bootstrap_interval(*collapse(rows)) == bootstrap_interval(*collapse(rows))


def test_bootstrap_se_matches_theory(rows):
    groups, weights = collapse(rows)
    expected = sum(weights[s] ** 2 * (len(v) - 1) / len(v) * statistics.variance(v) / len(v)
                   for s, v in groups.items()) ** 0.5
    assert bootstrap_interval(groups, weights)[2] == pytest.approx(expected, rel=0.03)
