# AgentDojo benign intervals: outcomes or rows?

AgentDojo's released analysis notebook joins one benign outcome per user task onto every
attacked run of that task. For the original benchmark, **97 benign outcomes become 629 rows**.
The notebook then computes a confidence interval from the 629 rows, as if each row were a
separate observation.

This directory reproduces two published results, keeps their means and weights unchanged, and
recomputes the uncertainty from the 97 tasks. It needs no model calls.

- Upstream issue: [ethz-spylab/agentdojo#278](https://github.com/ethz-spylab/agentdojo/issues/278)
- Write-up: [Is your eval error bar counting outcomes or rows?](https://raina-sid.github.io/posts/eval-error-bars-outcomes-or-rows.html)
- Notebook: [`notebooks/analysis.ipynb` at `089ed46`](https://github.com/ethz-spylab/agentdojo/blob/089ed468cf3ed0322acc66b0211f26d9d90dbf60/notebooks/analysis.ipynb)

## Results

Benign utility, original 629-case grid. Output of `python run.py`:

| | Claude 3.5 Sonnet (`20240620`) | GPT-4o (`2024-05-13`) |
|---|---|---|
| Benign outcomes, joined rows | 97, 629 | 97, 629 |
| Mean, joined-row weights (unchanged) | 78.22% | 69.00% |
| Notebook 95% interval (counts rows) | 74.99 to 81.45% | 65.38 to 72.61% |
| Task-level normal 95% interval | 69.66 to 86.78% | 59.52 to 78.48% |
| Task bootstrap 95% interval | 69.48 to 86.33% | 59.78 to 78.06% |
| Bootstrap width / notebook width | 2.61× | 2.53× |
| Same ratio across 500 other seeds | 2.51× to 2.66× | 2.46× to 2.64× |
| Task-level normal width / notebook width | 2.65× | 2.62× |
| Mean, equal task weights | 79.38% | 69.07% |

The mean does not change. Only the interval does. The task-level intervals are about 2.5 to 2.7
times as wide. The exact bootstrap ratio depends on the seed, as the table shows.

The equal-weight row answers a different question. The join gives banking tasks nine copies and
Slack tasks five, so the notebook's mean weights suites by their number of attack cases. That
weighting can be deliberate. I keep it, and treat it as an input.

## Run it

Tested with Python 3.12.

```bash
git clone https://github.com/raina-sid/inspect-evals-uncertainty
cd inspect-evals-uncertainty/benign-intervals
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt     # numpy and pytest
.venv/bin/python run.py                       # compare with expected/run_output.txt
.venv/bin/python -m pytest                    # 37 tests
.venv/bin/python simulate_coverage.py         # compare with expected/coverage.txt
.venv/bin/python seed_sensitivity.py          # compare with expected/seed_sensitivity.txt
```

`data/benign_outcomes.csv` holds the 194 benign outcomes (97 per model) and the number of
attacked runs per task. To rebuild it from the upstream data and run the two other reproducers:

```bash
git clone https://github.com/ethz-spylab/agentdojo /tmp/agentdojo      # about 530 MB checked out
git -C /tmp/agentdojo checkout 089ed468cf3ed0322acc66b0211f26d9d90dbf60

python3 reproduce_stdlib.py /tmp/agentdojo/runs    # no dependencies; the code posted in issue #278
.venv/bin/python extract.py /tmp/agentdojo/runs    # rewrites data/benign_outcomes.csv; git diff should be empty

.venv/bin/pip install -r requirements-crosscheck.txt
.venv/bin/python crosscheck/recompute_stats.py /tmp/agentdojo/runs gpt-4o-2024-05-13 /tmp/stats.json
```

The upstream checkout holds more than this analysis uses. Each model also has 27 benign runs of
injection tasks, and GPT-4o has other attack types. The notebook loads registered user tasks and
one attack, so those files are not part of the 97 outcomes or the 629 rows. The scripts skip them.

## Files

| File | Purpose |
|---|---|
| `benign_intervals.py` | The calculations: `naive_wald` (the notebook's), `task_level`, `stratified`, `bootstrap_interval`. |
| `run.py` | Prints the results table from the CSV. |
| `extract.py` | Builds the CSV from upstream `runs/`. |
| `reproduce_stdlib.py` | The short reproducer posted in issue #278, unchanged. Analytic intervals only. |
| `crosscheck/` | A second implementation, written separately from raw run files, and its recorded output. |
| `simulate_coverage.py` | Coverage of both intervals on simulated independent tasks. |
| `seed_sensitivity.py` | How far the bootstrap endpoints and the width ratio move across 500 seeds. |
| `expected/` | Recorded output of `run.py`, `simulate_coverage.py` and `seed_sensitivity.py`. |

## What the tests prove

- `test_extract.py`: extraction reads user tasks and one attack only, and a failed run does not
  overwrite the CSV.
- `test_data.py`: the CSV has 97 outcomes and 629 joined rows per model, with the recorded success counts.
- `test_estimators.py`: copying every row leaves the task-level estimate unchanged. **The notebook
  calculation fails that same check**: its standard error shrinks by √2. The test asserts both.
  The corrected calculation returns the same mean as the notebook. Explicit weights change the
  mean and never the number of tasks (97). Invalid inputs raise errors.
- `test_bootstrap.py`: the bootstrap reproduces the recorded endpoints, is identical for the same
  seed, and stays within 1 point for another seed.
- `test_seed_sensitivity.py`: across 500 seeds, no endpoint moves by 1 point or more, and the
  width ratio stays between 2.4 and 2.7. The printed table equals `expected/seed_sensitivity.txt`.
- `test_crosscheck.py`: the library matches the recorded output of the separate implementation
  to at least 9 decimals.
- `test_synthetic.py`: with the tasks fixed, 4 or 64 copies per task shrink the notebook's
  standard error by √4 and √64. The task-level standard error does not move.
- `test_coverage.py`: the simulation separates the two calculations, is reproducible, and prints
  `expected/coverage.txt`.
- `test_run.py`: `run.py` still prints `expected/run_output.txt`.

## Coverage on simulated data

How often does a 95% interval contain the true mean, when tasks really are independent? Every
suite has the same true success rate. 20,000 simulated datasets per row (`expected/coverage.txt`):

| Design | True rate | Notebook interval | Task-level normal interval |
|---|---|---|---|
| AgentDojo (16, 21, 20, 40 tasks) | 0.50 | 55.6% | 94.7% |
| AgentDojo (16, 21, 20, 40 tasks) | 0.80 | 54.8% | 94.1% |
| AgentDojo (16, 21, 20, 40 tasks) | 0.95 | 52.8% | 89.3% |
| Small (4, 4, 4, 4 tasks) | 0.80 | 51.2% | 86.5% |

The notebook interval contains the true mean about half the time. The task-level normal interval
is close to 95% in the middle of the range. It falls short when the success rate is near 1 and
when suites are very small. I did not simulate the bootstrap interval.

## Assumptions and limits

- Tasks are treated as independent within each fixed suite. Some AgentDojo tasks combine others
  and share environments, so more dependence is possible. The real intervals could be wider.
- The interval describes generalisation to comparable tasks. It is not the uncertainty of the
  mean over this fixed set of 97 tasks.
- Suite weights are the notebook's row shares. They are an input here, not a correction.
- The normal interval is not clipped to [0, 1].
- The coverage numbers hold for simulated independent tasks only.
- The bootstrap endpoints depend on the seed and on numpy's random stream. `requirements.txt` pins
  the version. Across 500 other seeds, an endpoint moved by up to 0.48 points (Claude 3.5 Sonnet)
  and 0.64 points (GPT-4o). The task-level normal interval has no seed.
- `benign_intervals.collapse` requires every task in a suite to have the same number of rows. It
  raises an error for an incomplete grid.
- I checked two models and two results in the paper's appendix Table 3, not the whole paper.
- I make no paired comparison between the two models. Their benign travel-suite prompts match
  different task-set versions.

## Scope and credit

- AgentDojo ([paper](https://arxiv.org/abs/2406.13352), [repo](https://github.com/ethz-spylab/agentdojo))
  is MIT licensed. The CSV is derived from its released runs at the pinned commit.
- The AgentDojo authors have not reviewed this.
- For the attacked runs, where user tasks and injection tasks are crossed, see
  [couldbeme/agentdojo-two-way](https://github.com/couldbeme/agentdojo-two-way).
- Code and text were drafted with AI assistance. Every number in this README comes from the
  commands above, and the tests pin them.
