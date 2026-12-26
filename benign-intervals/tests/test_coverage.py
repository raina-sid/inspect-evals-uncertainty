from simulate_coverage import coverage


def test_coverage_simulation_separates_the_two_calculations():
    notebook, task = coverage((16, 21, 20, 40), (9, 5, 7, 6), p=0.8, n_sim=4000, seed=1)
    assert notebook < 0.70          # counting rows gives far less than 95% coverage
    assert 0.90 < task < 0.97       # counting tasks is close to nominal for independent tasks


def test_coverage_without_copies_is_the_same_for_both():
    notebook, task = coverage((200,), (1,), p=0.5, n_sim=4000, seed=1)
    assert abs(notebook - task) < 0.01
    assert 0.93 < task < 0.97


def test_coverage_is_reproducible():
    args = ((16, 21, 20, 40), (9, 5, 7, 6))
    assert coverage(*args, p=0.8, n_sim=500, seed=3) == coverage(*args, p=0.8, n_sim=500, seed=3)


def test_coverage_table_matches_recorded_file(capsys):
    import simulate_coverage
    from expected import ROOT

    simulate_coverage.main()
    assert capsys.readouterr().out == (ROOT / "expected" / "coverage.txt").read_text()
