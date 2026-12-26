from expected import ROOT

import run


def test_run_output_matches_recorded_file(capsys):
    run.main()
    out = capsys.readouterr().out
    assert "97 benign outcomes -> 629 joined rows" in out
    assert "2.61x" in out and "2.53x" in out          # bootstrap width / notebook width
    assert "[74.99, 81.45]" in out and "[69.48, 86.33]" in out
    assert out == (ROOT / "expected" / "run_output.txt").read_text()
