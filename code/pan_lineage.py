#!/usr/bin/env python3
"""Does UGDH-high mean anything outside LUAD?

The biomarker claim in this repository is "UXS1 is a dependency in UGDH-high
LUAD". If the same split works in every tissue, that sentence is wrong in an
interesting way: UGDH is a general marker of UDP-glucuronate load, not a lung
marker, and the LUAD framing is an artefact of where we started looking.

If it works only where KEAP1 is commonly mutated, the published mechanism wins
and LUAD is just the best-sampled case.

Both are testable with the same files. Every cancer type with at least 15 lines
that have both UGDH expression and a UXS1 dependency score gets the same test,
and the p-values are Bonferroni-corrected across the number of types tested,
because twenty tissues will produce a hit by chance.

    python3 pan_lineage.py
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
DEP = os.path.join(HERE, "..", "dock", "depmap")
OUT = os.path.join(HERE, "..", "out")

MIN_N = 15
SEED = 43


def main():
    dep = pd.read_csv(os.path.join(DEP, "uxs1_gene_effect.csv"),
                      index_col=0).iloc[:, 0].dropna()
    dep.index = dep.index.astype(str)
    expr = pd.read_csv(os.path.join(DEP, "expr_subset.csv"), index_col=0)
    expr.index = expr.index.astype(str)
    expr.columns = [c.strip() for c in expr.columns]
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    code = model.set_index(model["ModelID"].astype(str))["OncotreeCode"]

    df = pd.DataFrame({"DEP": dep, "UGDH": expr["UGDH"]})
    df["TYPE"] = code.reindex(df.index)
    df = df.dropna(subset=["DEP", "UGDH", "TYPE"])

    rng = np.random.default_rng(SEED)
    rows = []
    for t, sub in df.groupby("TYPE"):
        if len(sub) < MIN_N:
            continue
        rho, p = spearmanr(sub["UGDH"], sub["DEP"])
        hi = sub[sub["UGDH"] > sub["UGDH"].median()]["DEP"]
        lo = sub[sub["UGDH"] <= sub["UGDH"].median()]["DEP"]
        _, p_mw = mannwhitneyu(hi, lo, alternative="less")
        # permutation p on the split, 2000 draws, to match the rest of the repo
        d = sub["DEP"].to_numpy()
        v = sub["UGDH"].to_numpy()
        obs = hi.mean() - lo.mean()
        null = np.empty(2000)
        for k in range(2000):
            pv = rng.permutation(v)
            null[k] = d[pv > np.median(v)].mean() - d[pv <= np.median(v)].mean()
        p_perm = float((null <= obs).mean())
        rows.append({"type": t, "n": len(sub), "rho": rho, "p_r": p,
                     "delta": obs, "p_mw": p_mw, "p_perm": p_perm})

    res = pd.DataFrame(rows).sort_values("rho")
    n_types = len(res)
    res["p_bonf"] = np.minimum(res["p_perm"] * n_types, 1.0)

    lines = [f"Does the UGDH split work outside LUAD? "
             f"{n_types} cancer types with n >= {MIN_N}, {len(df)} lines total", ""]
    lines.append("| cancer type | n | rho | split delta | perm p | Bonferroni p |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for _, r in res.iterrows():
        mark = " **" if r["p_bonf"] < 0.05 else ""
        lines.append(f"| {r['type']} | {int(r['n'])} | {r['rho']:+.3f} | "
                     f"{r['delta']:+.3f} | {r['p_perm']:.4f} | {r['p_bonf']:.4f}{mark} |")
    luad = res[res["type"] == "LUAD"]
    sig = res[res["p_bonf"] < 0.05]

    lines.append("")
    if len(luad):
        r = luad.iloc[0]
        rank = int((res["rho"] < r["rho"]).sum()) + 1
        lines.append(f"LUAD: rho {r['rho']:+.3f}, rank {rank} of {n_types} by rho, "
                     f"split delta {r['delta']:+.3f}")
    lines.append(f"types surviving Bonferroni: {len(sig)}"
                 + (f" ({', '.join(sig['type'])})" if len(sig) else ""))
    lines.append("")

    # Is the effect carried by KEAP1-mutant lines across tissues?
    mut_path = os.path.join(DATA, "OmicsSomaticMutationsMatrixDamaging.csv")
    if os.path.exists(mut_path):
        with open(mut_path) as fh:
            header = fh.readline().rstrip("\r\n").split(",")
        pos = next(i for i, c in enumerate(header) if c.startswith("KEAP1 ("))
        m = pd.read_csv(mut_path, usecols=[0, pos], header=0)
        m.columns = ["ModelID", "KEAP1"]
        m = m.set_index("ModelID")
        k = (pd.to_numeric(m["KEAP1"], errors="coerce").fillna(0) > 0)
        k = k.reindex(df.index).fillna(False)
        lines.append(f"KEAP1-mutant lines across all types: {int(k.sum())}")
        for label, sel in (("KEAP1 mutant", k), ("KEAP1 wild type", ~k)):
            sub = df[sel]
            if len(sub) >= 10:
                rho, p = spearmanr(sub["UGDH"], sub["DEP"])
                lines.append(f"  {label}: n={len(sub)}, rho(UGDH, dependency) "
                             f"{rho:+.3f}, p {p:.1e}")
        lines.append("")
        lines.append("If the rho survives in KEAP1-wild-type lines across tissues, UGDH")
        lines.append("is a marker of the pathway and not of the mutation.")
    else:
        lines.append("(mutation matrix missing; KEAP1 cross-check skipped)")

    path = os.path.join(OUT, "pan_lineage.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
