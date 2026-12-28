# Uncertainty in Inspect Evals: are the error bars computed over independent samples?

Of the 126 Inspect Evals tasks we could build, 87 report a plain `stderr()`, which assumes every sample is independent. Many datasets
contain shared units: several questions share a passage, an image, a scenario or a problem sheet, or
the design is crossed (e.g. user task × injection task). Plain SEs can miss this dependence.
The appropriate uncertainty estimate depends on the intended population. Changing the SE alone leaves
point estimates unchanged. Model comparisons require paired differences, not separate score SEs.

This repo is the working hub for that question. Discussion and the proposal live in
[inspect_evals#2605](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605); results get posted there.

## Workstreams

| workstream | who | status | where |
|---|---|---|---|
| Census: which tasks report plain `stderr()` over clustered samples | [@raina-sid](https://github.com/raina-sid) | done for 170/250 tasks | [`census/`](census/) |
| Effect sizes on real runs (lingoly_too, agie_lsat_rc, agentdojo one-way) | [@raina-sid](https://github.com/raina-sid) | done | [`effect-size/`](effect-size/) |
| AgentDojo: two-way clustering, pigeonhole bootstrap, coverage study | [@couldbeme](https://github.com/couldbeme) | done | [couldbeme/agentdojo-two-way](https://github.com/couldbeme/agentdojo-two-way) |
| cyse2 / cyse3 crossed designs | [@couldbeme](https://github.com/couldbeme) | done. cyse2: 178 of 1,845 prompt/variant pairs occur, so partly crossed. cyse3: 1,000 distinct image files, so not crossed at file level | [comment](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-8119162616) |
| cyse4_malware_analysis, cyse4_threat_intelligence: add `cluster=` to each task's `stderr()` | [@flying-coyote](https://github.com/flying-coyote) | reports a 6-file patch with tests, held until a maintainer decides | [comment](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-7996196147), [update](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-8132062471) |
| ZeroBench: which mean the reported standard error belongs to | [@Adam-Guerin](https://github.com/Adam-Guerin) | synthetic reproduction posted; asks whether to file a separate issue | [comment](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-8100005307) |
| AgentDojo eval: add `cluster=`; the key must include the suite name, because task IDs repeat across suites | [@couldbeme](https://github.com/couldbeme) | issue open, asked to be assigned | [inspect_evals#3069](https://github.com/UKGovernmentBEIS/inspect_evals/issues/3069), [comment](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-8119162616) |
| lingoly_too: sheet-clustered standard error per condition | [@raina-sid](https://github.com/raina-sid) | PR offered 2026-12-15, needs an assignment | [comment](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-7732021052) |
| mgsm: `question_id` is built from each translation's text, so `cluster="question_id"` never groups translations | [@zhouyi-xiaoxiao](https://github.com/zhouyi-xiaoxiao) | own issue, open since 2026-11-12, no other comments | [inspect_evals#2865](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2865) |
| AgentDojo benign intervals: copied outcomes counted as independent | [@raina-sid](https://github.com/raina-sid) | done | [`benign-intervals/`](benign-intervals/) |
| BBQ: shared-scenario structure and its effect on uncertainty | [@GBX-Max1220](https://github.com/GBX-Max1220) | in progress | [#1](https://github.com/raina-sid/inspect-evals-uncertainty/issues/1) |

Coordination happens in this repo's issues. Each person's work stays in whichever repo they prefer.

**Where this stands (2026-12-28).** Five people have posted analysis on #2605. No maintainer has commented on it. The only
maintainer action is the `needs-decision` label, added on 2026-10-13, and nobody is assigned. Inspect Evals accepts pull
requests only from approved contributors, or from someone a maintainer has assigned to a linked issue. None of us is on
the approved list, so none of the changes above can be opened as a pull request until a maintainer assigns it. None is
merged: no commit on `main` since 2026-10-01 changes these evals' standard errors.

## Results so far

**Census** ([`census/RESULTS.md`](census/RESULTS.md)). Scope: the first 170 of 250 registered tasks,
alphabetically. 126 constructed; 87 report a plain `stderr()`; 21 are verified as clustered, each
confirmed against example groups in the built dataset. A check of 10 random "not clustered" tasks found
no missed clusters.

**Effect sizes** ([`effect-size/RESULTS.md`](effect-size/RESULTS.md)). Computed with inspect_ai's own
`stderr()` vs `stderr(cluster=…)` on the same scores:

| task | clustered / plain SE |
|---|---|
| lingoly_too, original condition | 1.25× |
| lingoly_too, obfuscated condition | 2.76× |
| lingoly_too, pooled mean (not a reported condition score) | 2.89× |
| agentdojo, one-way (upstream released runs; [`agentdojo_oneway.py`](effect-size/agentdojo_oneway.py)) | 2.51–2.68× |
| agie_lsat_rc (model near ceiling) | 1.10× |

**Lingoly correction (2026-12-15):** the earlier table put condition means beside pooled SEs.
The pooled 2.89× result reproduces, but does not describe either condition mean. See the
[corrected results](effect-size/RESULTS.md) and
[upstream correction](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-7732021052).
The effective-n value of about 144 applies only to the pooled SE ratio, not either condition or a model comparison.

Two-way (CGM) on the same AgentDojo runs gives 2.71× (attack success) and 2.84× (utility) with the same script; couldbeme's repo covers all 28 pipelines plus coverage.

**AgentDojo benign intervals** ([`benign-intervals/`](benign-intervals/)). AgentDojo's released notebook joins 97 benign
outcomes onto 629 attacked rows and computes the interval from the rows. With the mean and weights
unchanged, task-level intervals are about 2.5 to 2.7 times as wide (bootstrap at the recorded seed: 2.61×
for Claude 3.5 Sonnet and 2.53× for GPT-4o; seed-free normal interval: 2.65× and 2.62×).
This is a copied-row problem in an analysis notebook, separate from the `stderr()` question above.
Reported upstream as [agentdojo#278](https://github.com/ethz-spylab/agentdojo/issues/278).
Write-up: [Is your eval error bar counting outcomes or rows?](https://raina-sid.github.io/posts/eval-error-bars-outcomes-or-rows.html).

**Census gap found by a contributor.** `cyse4_threat_intelligence` did not construct in the census run (missing `pypdf`), so it was not assessed.
[@flying-coyote](https://github.com/flying-coyote) read its bundled question file: 588 questions in 45 reports, key `report_id`. I recomputed
those counts at inspect_evals `4a585c7` and they match. The task puts `report_id` in each sample's metadata.

**Known limitation of the census signal.** Shared contexts were detected from text blocks of ≥200
characters. That undercounted BBQ, whose contexts are short; the corrected row is in the results. Other
short-context evals may be similarly undercounted.

## Reproducing

**Historical census versions:** inspect_evals `12d04e0`, inspect_ai main `4833f2e` (reports itself as 0.3.272), Python 3.12.
The census needs no model calls; the effect-size runs used `openai/gpt-5.6-luna`.
The Lingoly saved run has inconsistent revision/package metadata; see
[the provenance note](effect-size/RESULTS.md#saved-run-provenance) rather than treating it as a clean pinned checkout.

```bash
# census, stages 1–2: construct every registered task and record its metrics and dataset structure
cd census
python run_all.py stage12.jsonl
# stage 3a: flag candidate clusters among the plain-stderr tasks
python flag.py            # reads stage12.jsonl, writes stage3a_flags.json
cd ..
# effect size on any .eval log (KEY = a metadata field, or 'passage')
python effect-size/se_ratio.py <log.eval> <KEY>
# AgentDojo one-way and two-way SE from the upstream released runs (agentdojo @ 089ed46)
python effect-size/agentdojo_oneway.py <agentdojo>/runs/claude-3-7-sonnet-20250219
```

The census protocol, with its definitions and quoting rules, is in [`census/PROTOCOL.md`](census/PROTOCOL.md).
Note: "v1" in these files refers to an earlier, code-reading pass that is not included here.

---

_AI assistance: code and docs were drafted with an AI coding assistant (Claude). Every figure is reproducible
with the scripts in this repo; the `.eval` logs of the gpt-5.6-luna runs are not included but are available on request._
