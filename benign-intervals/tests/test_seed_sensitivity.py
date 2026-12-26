from expected import ROOT

import seed_sensitivity


def test_seed_table_matches_recorded_file(capsys):
    seed_sensitivity.main()
    assert capsys.readouterr().out == (ROOT / "expected" / "seed_sensitivity.txt").read_text()


def test_endpoints_move_by_less_than_one_point_across_seeds():
    for row in seed_sensitivity.table():
        assert row["max_endpoint_shift"] < 1.0
        assert 2.4 < row["ratio_min"] < row["ratio_max"] < 2.7
