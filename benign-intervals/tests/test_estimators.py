import math

import pytest

from benign_intervals import (collapse, naive_wald, normal_interval, stratified,
                              task_level)
from expected import TOL


def pct(interval):
    return tuple(100 * x for x in interval)


def assert_duplicate_invariant(estimator, rows):
    """Copying every row adds no evidence, so nothing about the estimate may change."""
    a, b = estimator(rows), estimator(list(rows) * 2)
    assert b.point == pytest.approx(a.point, abs=1e-12)
    assert b.se == pytest.approx(a.se, abs=1e-12)
    assert b.n_clusters == a.n_clusters


def test_task_level_is_duplicate_invariant(rows):
    assert_duplicate_invariant(task_level, rows)


def test_naive_fails_duplicate_invariance(rows):
    with pytest.raises(AssertionError):
        assert_duplicate_invariant(naive_wald, rows)
    assert naive_wald(list(rows) * 2).se == pytest.approx(naive_wald(rows).se / 2 ** 0.5)


def test_point_unchanged_and_intervals_reproduced(rows, exp):
    n, t = naive_wald(rows), task_level(rows)
    assert t.point == pytest.approx(n.point, abs=1e-12)        # the correction must not move the mean
    assert n.point == pytest.approx(float(exp["point"]), abs=1e-12)
    assert pct(normal_interval(n)) == pytest.approx(exp["naive"], abs=TOL)
    assert 100 * t.se == pytest.approx(exp["analytic_se"], abs=TOL)
    assert pct(normal_interval(t)) == pytest.approx(exp["analytic"], abs=TOL)


def test_cluster_count(rows):
    assert (naive_wald(rows).n_rows, task_level(rows).n_rows, task_level(rows).n_clusters) == (629, 629, 97)


def test_explicit_weights(rows, exp):
    groups, _ = collapse(rows)
    equal = {s: len(v) / 97 for s, v in groups.items()}
    assert 100 * stratified(groups, equal).point == pytest.approx(exp["equal_point"], abs=TOL)
    only_banking = {s: float(s == "banking") for s in groups}
    e = stratified(groups, only_banking)
    assert e.point == pytest.approx(12 / 16)
    assert e.n_clusters == 97


def test_inconsistent_copies_raise():
    with pytest.raises(ValueError):
        collapse([("a", "user_task_0", 1), ("a", "user_task_0", 0),
                  ("a", "user_task_1", 1), ("a", "user_task_1", 1)])


def test_unequal_copies_within_suite_raise():
    with pytest.raises(ValueError, match="suite 'a'"):
        collapse([("a", "user_task_0", 1), ("a", "user_task_0", 1), ("a", "user_task_1", 0)])


def test_constant_suite_is_finite():
    e = stratified({"a": [1, 1, 1], "b": [0, 1, 1]}, {"a": 0.5, "b": 0.5})
    assert math.isfinite(e.se)
    assert e.se == pytest.approx(1 / 6)      # only suite b contributes: sqrt(0.5**2 * (1/3) / 3)


def test_single_task_suite_raises():
    with pytest.raises(ValueError):
        stratified({"a": [1], "b": [0, 1]}, {"a": 0.5, "b": 0.5})


def test_bad_weights_raise():
    with pytest.raises(ValueError):
        stratified({"a": [0, 1], "b": [0, 1]}, {"a": 0.5, "b": 0.6})
    with pytest.raises(ValueError):
        stratified({"a": [0, 1], "b": [0, 1]}, {"a": 1.0})


def test_empty_input_raises():
    with pytest.raises(ValueError):
        naive_wald([])
    with pytest.raises(ValueError):
        collapse([])
