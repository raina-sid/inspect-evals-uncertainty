import json

import pytest

from benign_intervals import bootstrap_interval, collapse, naive_wald, task_level
from expected import ROOT

CROSS = ROOT / "crosscheck" / "expected"
Z = 1.959963984540054


def test_library_agrees_with_separate_implementation(rows, model):
    ref = json.loads((CROSS / f"stats_{model}.json").read_text())
    n, t = naive_wald(rows), task_level(rows)
    lo, hi, se = bootstrap_interval(*collapse(rows))
    assert n.point == pytest.approx(ref["notebook_wald_629"]["point"], abs=1e-12)
    assert n.point - Z * n.se == pytest.approx(ref["notebook_wald_629"]["lo_sm"], abs=1e-9)
    assert t.se == pytest.approx(ref["stratified_analytic"]["expanded"]["se"], abs=1e-12)
    assert (lo, hi, se) == pytest.approx(
        [ref["bootstrap_seed"]["expanded"][k] for k in ("lo", "hi", "boot_se")], abs=1e-12)
