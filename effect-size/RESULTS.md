# Effect-size check: results (pre-registered in PREREG.md)

## Correction: match each SE to its mean (2026-12-15)

The earlier Lingoly-TOO row placed `original_mean 0.530 / obfuscated_mean 0.393` beside SEs
calculated over all 1,203 samples. Those SEs describe the pooled mean, not either condition mean.
The original pooled calculation reproduces. Its presentation was misleading.

Recomputing the same saved run separately for each condition gives:

| population | n | sheets | mean | plain SE | clustered SE | ratio |
|---|---:|---:|---:|---:|---:|---:|
| Original (`obfuscated == "False"`) | 173 | 82 | 0.529526 | 0.0310869 | 0.0387067 | **1.25×** |
| Obfuscated (`obfuscated == "True"`) | 1,030 | 82 | 0.392754 | 0.0121720 | 0.0336239 | **2.76×** |
| Pooled (historical calculation, retained) | 1,203 | 82 | 0.412423 | 0.0114192 | 0.0330031 | **2.89×** |

The cluster key is `overall_question_n`. All 82 sheets appear in both conditions; no sample
is missing the key. Scores are fractional per-row values, not binary outcomes.

Inspect's results agree with separate NumPy and standard-library formula implementations to
numerical precision. Both condition means and the pooled plain SE reproduce the log header.
These are standard errors, not confidence intervals or tests of the original–obfuscated difference.

**Comparison correction.** A larger SE for an individual score does not establish that a difference
between models is insignificant. That requires paired outcomes on compatible cases and an
appropriate dependence model. The previous interpretation that 1,203 samples carry the information
of 144 independent samples was too broad. About 144 is the variance-equivalent calculation
`1203 / (clustered_SE / plain_SE)^2` for the pooled mean only. It is not a literal independent-sample
count or a general sample-size prescription.

The correction and focused change proposal are posted in
[inspect_evals #2605](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605#issuecomment-7732021052).

## Saved-run provenance

- Model: `openai/gpt-5.6-luna`, run on 30 September 2026, one epoch.
- Final log: `2026-09-30T20-53-36-00-00_lingoly-too_oSEfkWsemNf97DgYx8L4HA.eval`.
- SHA256: `1fbcbe7ab1be985c405a6ac8d998400c4be7a892ebbb2638803f5568563fb8e9`.
- Reader used for the offline reproduction: inspect-ai 0.3.272.
- The log records revision `12d04e0` with a dirty checkout, while its inspect_evals package metadata
  contains `g244e43cc9`. These do not establish an exact clean source revision. Earlier documentation
  stated `12d04e0` without this qualification.
- The final log has 1,203 scored samples. It also contains 18 superseded, unscored ZIP entries.
  Inspect reads the final entry for each sample; the reproduction did not double-count them.

The original run stopped at 1,178 samples. A retry preserved those samples and completed the remaining
25. The final evaluation ID differs from the partial run's ID. The old description "on the same log"
was imprecise about this distinction. Raw logs are not committed here.

## Other measured results

| task | n | clusters | mean | plain SE | clustered SE | ratio |
|---|---:|---:|---:|---:|---:|---:|
| agie_lsat_rc (cluster = passage) | 269 | 40 | accuracy 0.937 | 0.0149 | 0.0164 | **1.10×** |

This historical result used `openai/gpt-5.6-luna`, one epoch, and Inspect's `stderr()` and
`stderr(cluster=...)` on the same scores. It was not rerun as part of the Lingoly correction.
The SE ratio depends on the observed covariance within clusters; there is no universal correction factor.

AgentDojo's released Claude 3.7 runs gave 2.51× for attack success clustered by injection task and
2.68× for utility clustered by user task. These are single-score calculations, not paired-model tests.
See `agentdojo_oneway.py` and couldbeme's separately credited crossed-design work in the main README.

## Reproduction scope

`se_ratio.py` computes pooled SEs over the scored samples in an input log. It does not select
Lingoly conditions or automatically match an SE to a displayed metric. Filter to the intended
condition before interpreting a result as that condition's uncertainty.

The original protocol in `PREREG.md` is retained unchanged. This correction does not rewrite it or
claim that the condition-specific analysis was pre-registered. No new model calls were needed.
