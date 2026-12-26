import random

import pytest

from benign_intervals import expand, naive_wald, task_level


def test_more_copies_do_not_add_evidence():
    rng = random.Random(7)
    groups = {s: [int(rng.random() < 0.7) for _ in range(30)] for s in ("a", "b")}
    base_naive = naive_wald(expand(groups, {"a": 1, "b": 1}))
    base_task = task_level(expand(groups, {"a": 1, "b": 1}))
    for k in (4, 64):
        rows = expand(groups, {"a": k, "b": k})
        assert naive_wald(rows).se == pytest.approx(base_naive.se / k ** 0.5, rel=1e-12)
        assert task_level(rows).se == pytest.approx(base_task.se, abs=1e-12)
        assert task_level(rows).n_clusters == 60
        assert task_level(rows).n_rows == 60 * k

