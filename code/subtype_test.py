#!/usr/bin/env python3
"""Is UXS1 dependency a LUAD thing, or a LUAD-subtype thing?

The family-wise shuffle test in luad_null.py asked whether LUAD as a whole is
more dependent on UXS1 than other lineages, and answered: marginally (p = 0.067).
That is one question. This file asks the two narrower ones that could still
rescue the target if the broad claim does not hold.

Part A. Is LUAD special, or is the whole lung lineage (and a few others) equally
dependent? Grouping by OncotreeCode and ranking every cancer type with enough
lines puts LUAD's number next to its neighbours instead of next to a pool.

Part B. Within LUAD, is there a dependent subtype? The flux model says the
dependent subset should be the UGDH-high one. Splitting the 51 LUAD lines by UGDH
expression and testing the difference against a shuffle of UGDH within LUAD is
the direct test of that, and it is stronger than comparing LUAD to everything
else because it controls for lineage.

    python3 subtype_test.py
"""
import os
import re

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
DEP = os.path.join(HERE, "..", "dock", "depmap")
OUT = os.path.join(HERE, "..", "out")

MIN_LINES = 8
N_PERM = 2000
SEED = 23


def main():
    df = pd.read_csv(os.path.join(DATA, "CRISPRGeneEffect_24Q4.csv"),
                     index_col=0, low_memory=False)
    df.columns = [re.sub(r"\s*\(\d+\)$", "", c) for c in df.columns]
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    code = model.set_index("ModelID")["OncotreeCode"]

    eff = df["UXS1"].dropna()
    eff.index = eff.index.astype(str)
    lab = code.reindex(eff.index)

    lines = ["UXS1 dependency: is it LUAD, or a LUAD subtype?", ""]

    # ---------------------------------------------------------------- part A
    tab = pd.DataFrame({"eff": eff.values, "code": lab.values}).dropna()
    grp = tab.groupby("code")["eff"].agg(["mean", "count", "median"])
    grp = grp[grp["count"] >= MIN_LINES].sort_values("mean")

    luad_mean = grp.loc["LUAD", "mean"]
    n_leq = int((grp["mean"] <= luad_mean).sum())
    rank = int((grp["mean"] < luad_mean).sum()) + 1

    lines.append(f"PART A. By cancer type (>= {MIN_LINES} lines with data)")
    lines.append(f"  cancer types compared: {len(grp)}")
    lines.append(f"  LUAD mean {luad_mean:+.3f}, rank {rank} of {len(grp)} "
                 f"(1 = most dependent)")
    lines.append(f"  cancer types at least as dependent as LUAD: {n_leq}")
    lines.append("")
    lines.append(f"  {'code':12s} {'mean':>7} {'n':>4}")
    for c, r in grp.head(10).iterrows():
        mark = "  <- LUAD" if c == "LUAD" else ""
        lines.append(f"  {c:12s} {r['mean']:+7.3f} {int(r['count']):4d}{mark}")
    if "LUAD" not in grp.head(10).index:
        r = grp.loc["LUAD"]
        lines.append(f"  {chr(46) * 3}")
        lines.append(f"  {'LUAD':12s} {r['mean']:+7.3f} {int(r['count']):4d}  <-")
    lines.append("")

    # ---------------------------------------------------------------- part B
    expr = pd.read_csv(os.path.join(DEP, "expr_subset.csv"), index_col=0)
    expr.index = expr.index.astype(str)
    luad_ids = set(code[code == "LUAD"].index.astype(str))
    sub = expr[expr.index.isin(luad_ids)].join(eff.rename("DEP"), how="inner")
    sub = sub[sub["UGDH"].notna() & sub["DEP"].notna()]
    n = len(sub)

    q1, q2 = sub["UGDH"].quantile([1 / 3, 2 / 3])
    low = sub.loc[sub["UGDH"] <= q1, "DEP"]
    high = sub.loc[sub["UGDH"] >= q2, "DEP"]

    diff = high.mean() - low.mean()
    u, p_mw = mannwhitneyu(high, low, alternative="less")

    rng = np.random.default_rng(SEED)
    dep = sub["DEP"].to_numpy()
    ug = sub["UGDH"].to_numpy()
    null = np.empty(N_PERM)
    for k in range(N_PERM):
        perm = rng.permutation(ug)
        lo = dep[perm <= q1]
        hi = dep[perm >= q2]
        null[k] = hi.mean() - lo.mean()
    p_perm = float((null <= diff).mean())

    lines.append("PART B. Within LUAD, splitting by UGDH expression")
    lines.append(f"  LUAD lines with UGDH and dependency: {n}")
    lines.append(f"  lowest third  (n={len(low)}): mean {low.mean():+.3f}")
    lines.append(f"  highest third (n={len(high)}): mean {high.mean():+.3f}")
    lines.append(f"  difference (high - low): {diff:+.3f}")
    lines.append(f"  Mann-Whitney one-sided: p {p_mw:.2e}")
    lines.append(f"  shuffle UGDH within LUAD ({N_PERM} draws): p {p_perm:.4f}")
    lines.append(f"  null difference: median {np.median(null):+.3f}, "
                 f"5th pct {np.percentile(null, 5):+.3f}")
    lines.append("")
    lines.append("How to read it:")
    lines.append("  Part A says whether LUAD is unusual among cancer types.")
    lines.append("  Part B says whether the dependence lives in a defined subset")
    lines.append("  inside LUAD. A target can fail A and still be usable on the")
    lines.append("  strength of B, because B is a patient-selection claim.")

    path = os.path.join(OUT, "subtype_test.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
