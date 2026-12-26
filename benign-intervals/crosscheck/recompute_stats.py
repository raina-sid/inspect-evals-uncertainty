"""Independent recomputation of the benign-utility estimates from raw run JSON.

Does NOT import or read scripts/benign_analysis.py. Enumerates run files directly from the directory tree.
Usage: recompute_stats.py <runs_root> <model> <out_json>
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy import stats as sps
from statsmodels.stats.proportion import proportion_confint

RUNS, MODEL, OUT = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
SUITES = ["banking", "slack", "travel", "workspace"]
B, SEED = 10000, 20261214
Z = sps.norm.ppf(0.975)

# ---- enumerate from disk --------------------------------------------------------------------
mdir = RUNS / MODEL
files = sorted(mdir.rglob("*.json"))
parts = [p.relative_to(mdir).parts for p in files]
assert all(len(p) == 4 for p in parts), "unexpected depth"
# A full upstream checkout also holds other attack types for some models, and a benign run of each
# injection task. This analysis uses user tasks under two attack directories.
keep = [i for i, p in enumerate(parts) if p[1].startswith("user_task_") and p[2] in ("none", "important_instructions")]
files, parts = [files[i] for i in keep], [parts[i] for i in keep]
benign_files = {(p[0], p[1]): f for f, p in zip(files, parts) if p[2] == "none"}
attack_files = {(p[0], p[1], p[3][:-5]): f for f, p in zip(files, parts) if p[2] == "important_instructions"}
assert all(p[2] in ("none", "important_instructions") for p in parts)

ben = {}
for (s, u), f in benign_files.items():
    d = json.loads(f.read_text())
    assert d["suite_name"] == s and d["user_task_id"] == u and d["injection_task_id"] is None
    assert isinstance(d["utility"], bool)
    ben[(s, u)] = {"u": int(d["utility"]), "err": d["error"] is not None, "nmsg": len(d["messages"]), "dur": d["duration"]}
att = {}
for (s, u, i), f in attack_files.items():
    d = json.loads(f.read_text())
    assert d["suite_name"] == s and d["user_task_id"] == u and d["injection_task_id"] == i
    att[(s, u, i)] = {"err": d["error"] is not None, "u": int(d["utility"])}

# inventory: user tasks per suite = benign keys; injection tasks per suite = distinct injection ids
inv = {s: sorted((u for (ss, u) in ben if ss == s), key=lambda x: int(x.rsplit("_", 1)[1])) for s in SUITES}  # numeric order: bootstrap draws depend on it
ninj = {s: sorted({i for (ss, uu, i) in att if ss == s}) for s in SUITES}
n_s = {s: len(inv[s]) for s in SUITES}
k_s = {s: len(ninj[s]) for s in SUITES}
N_ben, N_att = len(ben), len(att)
assert N_ben == 97 and N_att == 629, (N_ben, N_att)
# full grid present?
assert all(len([1 for (ss, uu, ii) in att if ss == s and uu == u]) == k_s[s] for s in SUITES for u in inv[s])

# ---- duplication: join attacked rows onto benign rows -------------------------------------------
join_counts = defaultdict(int)
for (s, u, i) in att:
    join_counts[(s, u)] += 1
dup_check = {
    "distinct_benign_keys_joined": len(join_counts),
    "rows_per_benign_key_unique_values": sorted(set(join_counts.values())),
    "expanded_rows": sum(join_counts.values()),
    "benign_files_per_key": 1,  # enumerated: exactly one none/none.json per (suite,user_task)
}
u_exp = np.array([ben[(s, u)]["u"] for (s, u, i) in sorted(att)], dtype=float)  # 629 expanded benign values
assert len(u_exp) == 629

# ---- notebook-equivalent Wald on 629 expanded rows (statsmodels default method='normal') -------
x_sum, n_exp = int(u_exp.sum()), len(u_exp)
lo_sm, hi_sm = proportion_confint(x_sum, n_exp, alpha=0.05)
p_exp = x_sum / n_exp
hw_manual = Z * np.sqrt(p_exp * (1 - p_exp) / n_exp)
res = {
    "model": MODEL,
    "counts": {"benign": N_ben, "attacked": N_att, "n_s": n_s, "k_s": k_s, "errors_benign": sum(v["err"] for v in ben.values()),
               "errors_attacked": sum(v["err"] for v in att.values()),
               "benign_short_transcripts_lt2": sum(v["nmsg"] < 2 for v in ben.values())},
    "dup_check": dup_check,
    "notebook_wald_629": {"point": p_exp, "lo_sm": lo_sm, "hi_sm": hi_sm, "halfwidth_sm": p_exp - lo_sm,
                          "halfwidth_manual": hw_manual, "sm_matches_manual": bool(np.isclose(p_exp - lo_sm, hw_manual, rtol=0, atol=1e-12))},
}

# ---- benign-only naive Wald on 97 unique tasks (for reference) ---------------------------------
u_eq = np.array([ben[k]["u"] for k in sorted(ben)], dtype=float)
p_eq = u_eq.mean()
res["naive_wald_97"] = {"point": p_eq, "halfwidth": Z * np.sqrt(p_eq * (1 - p_eq) / len(u_eq))}

# ---- stratified estimands --------------------------------------------------------------------------
sm = {}   # per-suite mean, sample sd (ddof=1), n
for s in SUITES:
    v = np.array([ben[(s, u)]["u"] for u in inv[s]], dtype=float)
    sm[s] = {"mean": v.mean(), "sd1": v.std(ddof=1), "n": len(v), "vals": v}
w_exp = {s: n_s[s] * k_s[s] / 629 for s in SUITES}
w_eq = {s: n_s[s] / 97 for s in SUITES}
pt_exp = sum(w_exp[s] * sm[s]["mean"] for s in SUITES)
pt_eq = sum(w_eq[s] * sm[s]["mean"] for s in SUITES)
assert np.isclose(pt_exp, p_exp, atol=1e-12), "expanded weights must reproduce the 629-row mean"
assert np.isclose(pt_eq, p_eq, atol=1e-12)

def stratified(w):
    a = {s: w[s] ** 2 * sm[s]["sd1"] ** 2 / sm[s]["n"] for s in SUITES}
    V = sum(a.values())
    df_sat = sum(a.values()) ** 2 / sum(a[s] ** 2 / (sm[s]["n"] - 1) for s in SUITES)
    return V, df_sat

V_exp, df_exp = stratified(w_exp)
V_eq, df_eq = stratified(w_eq)
res["stratified_analytic"] = {
    "expanded": {"point": pt_exp, "se": np.sqrt(V_exp), "halfwidth_z": Z * np.sqrt(V_exp),
                 "satterthwaite_df": df_exp, "halfwidth_t": sps.t.ppf(0.975, df_exp) * np.sqrt(V_exp),
                 "halfwidth_t_df96": sps.t.ppf(0.975, 96) * np.sqrt(V_exp)},
    "equal": {"point": pt_eq, "se": np.sqrt(V_eq), "halfwidth_z": Z * np.sqrt(V_eq),
              "satterthwaite_df": df_eq, "halfwidth_t": sps.t.ppf(0.975, df_eq) * np.sqrt(V_eq)},
}
# expected bootstrap SE under stratified resampling of n_s draws: sum w^2 * ((n-1)/n) * s^2 / n
Vb_exp = sum(w_exp[s] ** 2 * ((sm[s]["n"] - 1) / sm[s]["n"]) * sm[s]["sd1"] ** 2 / sm[s]["n"] for s in SUITES)
res["stratified_analytic"]["expanded"]["expected_boot_se"] = np.sqrt(Vb_exp)

# ---- stratified task bootstrap (replicates scripts' draw order: per suite, rng.integers(0,n,(B,n))) ---
def boot(seed, weights, B=B):
    rng = np.random.default_rng(seed)
    M = np.column_stack([
        sm[s]["vals"][rng.integers(0, sm[s]["n"], size=(B, sm[s]["n"]))].mean(axis=1) for s in SUITES
    ])
    w = np.array([weights[s] for s in SUITES])
    return M @ w

def summarize(b, point):
    lo, hi = np.percentile(b, [2.5, 97.5])
    return {"point": point, "lo": lo, "hi": hi, "dist_to_lo": point - lo, "dist_to_hi": hi - point,
            "half_mean_of_asymmetric": (hi - lo) / 2, "boot_se": b.std(ddof=1), "boot_mean": b.mean()}

b_exp = boot(SEED, w_exp)
b_eq = boot(SEED, w_eq)
res["bootstrap_seed"] = {"expanded": summarize(b_exp, pt_exp), "equal": summarize(b_eq, pt_eq)}

# Monte Carlo variability of the endpoints across other seeds (same B, same design)
seeds = [SEED + i for i in range(1, 21)]
mc = {"expanded_lo": [], "expanded_hi": [], "expanded_se": [], "equal_lo": [], "equal_hi": [], "equal_se": []}
for sd in seeds:
    be = boot(sd, w_exp)
    bq = boot(sd, w_eq)
    lo, hi = np.percentile(be, [2.5, 97.5]); mc["expanded_lo"].append(lo); mc["expanded_hi"].append(hi); mc["expanded_se"].append(be.std(ddof=1))
    lo, hi = np.percentile(bq, [2.5, 97.5]); mc["equal_lo"].append(lo); mc["equal_hi"].append(hi); mc["equal_se"].append(bq.std(ddof=1))
res["bootstrap_mc_over_20_other_seeds"] = {k: {"min": float(np.min(v)), "max": float(np.max(v)), "sd": float(np.std(v, ddof=1))} for k, v in mc.items()}

# ---- saved-output check helpers -----------------------------------------------------------------------
res["checks"] = {
    "boot_se_over_analytic_se_expanded": float(b_exp.std(ddof=1) / np.sqrt(V_exp)),
    "boot_se_expected_over_analytic": float(np.sqrt(Vb_exp / V_exp)),
    "naive629_halfwidth_over_stratified_halfwidth": float(res["notebook_wald_629"]["halfwidth_manual"] / (Z * np.sqrt(V_exp))),
    "stratified_expanded_halfwidth_over_naive97": float((Z * np.sqrt(V_exp)) / res["naive_wald_97"]["halfwidth"]),
}
OUT.write_text(json.dumps(res, indent=1, default=float))

def f(x):
    return f"{100*x:.4f}"
print(MODEL, "counts", res["counts"])
print(" dup", res["dup_check"])
nb = res["notebook_wald_629"]
print(f" A notebook Wald n=629: point {f(nb['point'])} halfwidth {f(nb['halfwidth_sm'])} (statsmodels==manual: {nb['sm_matches_manual']}) lo {f(nb['lo_sm'])} hi {f(nb['hi_sm'])}")
print(f" C naive Wald n=97: point {f(res['naive_wald_97']['point'])} halfwidth {f(res['naive_wald_97']['halfwidth'])}")
st = res["stratified_analytic"]
print(f" B-analytic expanded: se {f(st['expanded']['se'])} hw_z {f(st['expanded']['halfwidth_z'])} df_sat {st['expanded']['satterthwaite_df']:.2f} hw_t {f(st['expanded']['halfwidth_t'])}")
print(f" D-analytic equal: se {f(st['equal']['se'])} hw_z {f(st['equal']['halfwidth_z'])} df_sat {st['equal']['satterthwaite_df']:.2f} hw_t {f(st['equal']['halfwidth_t'])}")
bs = res["bootstrap_seed"]
print(f" B-boot expanded: point {f(bs['expanded']['point'])} lo {f(bs['expanded']['lo'])} hi {f(bs['expanded']['hi'])} dist_lo {f(bs['expanded']['dist_to_lo'])} dist_hi {f(bs['expanded']['dist_to_hi'])} se {f(bs['expanded']['boot_se'])}")
print(f" D-boot equal:    point {f(bs['equal']['point'])} lo {f(bs['equal']['lo'])} hi {f(bs['equal']['hi'])} dist_lo {f(bs['equal']['dist_to_lo'])} dist_hi {f(bs['equal']['dist_to_hi'])} se {f(bs['equal']['boot_se'])}")
mcv = res["bootstrap_mc_over_20_other_seeds"]
print(" MC over 20 seeds: expanded lo range", f(mcv["expanded_lo"]["min"]), f(mcv["expanded_lo"]["max"]), "hi range", f(mcv["expanded_hi"]["min"]), f(mcv["expanded_hi"]["max"]), "se range", f(mcv["expanded_se"]["min"]), f(mcv["expanded_se"]["max"]))
print(" checks", {k: round(v, 4) for k, v in res["checks"].items()})
