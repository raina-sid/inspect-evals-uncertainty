import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from expected import EXPECTED, load_csv  # noqa: E402


@pytest.fixture(params=sorted(EXPECTED))
def model(request):
    return request.param


@pytest.fixture
def exp(model):
    return EXPECTED[model]


@pytest.fixture
def rows(model):
    """The joined table: each benign outcome repeated once per attacked run of that task."""
    from benign_intervals import expand

    groups, copies = {}, {}
    for suite, _task, utility, k in load_csv(model):
        groups.setdefault(suite, []).append(utility)
        copies[suite] = k
    return expand(groups, copies)
