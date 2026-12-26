from expected import EXPECTED, SUITES, load_csv


def test_counts_and_totals():
    for model, exp in EXPECTED.items():
        rows = load_csv(model)
        assert len(rows) == 97
        assert {s: sum(u for su, _, u, _ in rows if su == s) for s in SUITES} == exp["successes"]
        assert sum(c for *_, c in rows) == 629
        assert sum(u * c for _, _, u, c in rows) == exp["point"].numerator
