#!/usr/bin/env python3
"""Is UGDH-high the right cut? Three ways it could be wrong.

The published biomarker for UXS1 dependency is UGDH: expression rho -0.591, and
the UGDH-high third of LUAD lines is far more dependent than the low third. Three
things were never tested.

1. The cut. A tertile is a choice. If the result only exists at one quantile it is
   a fishing expedition, not a biomarker.
2. A second gene. UGP2 sits upstream of UGDH in the same pathway, so a two-gene
   score might beat one gene - and picking the best of six scores after seeing the
   data is exactly how false discoveries happen, so the best score is compared
   against a max-statistic null that also picks the best of six.
3. KEAP1. This is the one that matters. The 2025 Cancer Research paper (Gebru et
   al.) says the dependency is driven by KEAP1 loss, which stabilises NRF2, which
   transcribes UGDH. If so, UGDH expression is a proxy and KEAP1 mutation is the
   real cut. That is testable here and had not been tested.

    python3 cut_test.py
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
DEP = os.path.join(HERE, "..", "dock", "depmap")
OUT = os.path.join(HERE, "..", "out")

LINEAGE = "LUAD"
N_PERM = 5000
SEED = 41


def load_mut(genes):
    """Damaging somatic mutations as booleans, columns named GENE (entrez)."""
    path = os.path.join(DATA, "OmicsSomaticMutationsMatrixDamaging.csv")
    if not os.path.exists(path):
        raise SystemExit(f"ERROR: missing {path} (figshare file 51065747)")
    with open(path) as fh:
        header = fh.readline().rstrip("\r\n").split(",")
    pos = {}
    for g in genes:
        hit = next((i for i, c in enumerate(header) if c.startswith(g + " (")), None)
        if hit is None:
            raise SystemExit(f"ERROR: no column for {g} in the mutation matrix")
        pos[g] = hit
    df = pd.read_csv(path, usecols=[0] + list(pos.values()), header=0)
    df.columns = ["ModelID"] + list(pos)
    df = df.set_index("ModelID")
    return df.apply(pd.to_numeric, errors="coerce").fillna(0) > 0


def main():
    dep = pd.read_csv(os.path.join(DEP, "uxs1_gene_effect.csv"),
                      index_col=0).iloc[:, 0].dropna()
    dep.index = dep.index.astype(str)
    expr = pd.read_csv(os.path.join(DEP, "expr_subset.csv"), index_col=0)
    expr.index = expr.index.astype(str)
    expr.columns = [c.strip() for c in expr.columns]
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    luad = set(model.loc[model["OncotreeCode"] == LINEAGE, "ModelID"].astype(str))

    df = pd.DataFrame({"DEP": dep, "UGDH": expr["UGDH"], "UGP2": expr["UGP2"],
                       "UXS1": expr["UXS1"]})
    df = df[df.index.isin(luad)].dropna(subset=["DEP", "UGDH", "UGP2", "UXS1"])
    n = len(df)

    lines = [f"Is UGDH-high the right cut? {LINEAGE}, n={n}", ""]

    # 1. the cut ---------------------------------------------------------------
    lines.append("## 1. Does the result depend on where the cut is drawn?")
    lines.append("")
    lines.append("| cut | high n | low n | dep high | dep low | delta | MW p |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    cuts = [("median", 0.5), ("tertile", 1 / 3), ("quartile", 0.25)]
    for label, q in cuts:
        hi = df[df["UGDH"] >= df["UGDH"].quantile(1 - q)]
        lo = df[df["UGDH"] <= df["UGDH"].quantile(q)]
        u, p = mannwhitneyu(hi["DEP"], lo["DEP"], alternative="less")
        lines.append(f"| {label} | {len(hi)} | {len(lo)} | {hi['DEP'].mean():+.3f} | "
                     f"{lo['DEP'].mean():+.3f} | {hi['DEP'].mean() - lo['DEP'].mean():+.3f} | "
                     f"{p:.1e} |")
    lines.append("")

    # 2. a second gene ---------------------------------------------------------
    z = (df[["UGDH", "UGP2", "UXS1"]] - df[["UGDH", "UGP2", "UXS1"]].mean())
    z = z / df[["UGDH", "UGP2", "UXS1"]].std()
    cands = {
        "UGDH": z["UGDH"],
        "UGP2": z["UGP2"],
        "UGDH + UGP2": (z["UGDH"] + z["UGP2"]) / 2,
        "UGDH - UGP2": z["UGDH"] - z["UGP2"],
        "UGDH + UXS1": (z["UGDH"] + z["UXS1"]) / 2,
        "all three": z.mean(axis=1),
    }
    depv = df["DEP"].to_numpy()
    rhos = {k: spearmanr(v, depv)[0] for k, v in cands.items()}
    best = min(rhos, key=lambda k: rhos[k])

    rng = np.random.default_rng(SEED)
    Z = np.column_stack([cands[k].to_numpy() for k in cands])
    max_null = np.empty(N_PERM)
    for i in range(N_PERM):
        d = rng.permutation(depv)
        max_null[i] = max(abs(spearmanr(Z[:, j], d)[0]) for j in range(Z.shape[1]))
    p_fw = float((max_null >= abs(rhos[best])).mean())

    lines.append("## 2. Does a second gene beat UGDH alone?")
    lines.append("")
    lines.append("| score | rho vs dependency |")
    lines.append("|---|---:|")
    for k, r in sorted(rhos.items(), key=lambda kv: kv[1]):
        lines.append(f"| {k} | {r:+.3f} |")
    lines.append("")
    lines.append(f"Best of the six: {best}, rho {rhos[best]:+.3f}. Max-statistic shuffle "
                 f"p = {p_fw:.4f}")
    lines.append("(the null also takes the best of six each time, so this already pays "
                 "for the search)")
    lines.append("")

    # 3. KEAP1 ----------------------------------------------------------------
    mut = load_mut(["KEAP1", "NFE2L2"]).reindex(df.index).fillna(False)
    lines.append("## 3. Is KEAP1 mutation the real cut?")
    lines.append("")
    lines.append("| group | n | mean UXS1 dependency | mean UGDH expr |")
    lines.append("|---|---:|---:|---:|")
    for g in ("KEAP1", "NFE2L2"):
        m = mut[g].astype(bool)
        for label, sel in ((f"{g} mutant", m), (f"{g} wild type", ~m)):
            sub = df[sel]
            lines.append(f"| {label} | {len(sub)} | {sub['DEP'].mean():+.3f} | "
                         f"{sub['UGDH'].mean():+.3f} |")
    lines.append("")

    km = mut["KEAP1"].astype(bool)
    if km.sum() >= 3 and (~km).sum() >= 3:
        u, p = mannwhitneyu(df.loc[km, "DEP"], df.loc[~km, "DEP"], alternative="less")
        du, pu = mannwhitneyu(df.loc[km, "UGDH"], df.loc[~km, "UGDH"],
                              alternative="greater")
        lines.append(f"KEAP1-mutant lines are more dependent: delta "
                     f"{df.loc[km, 'DEP'].mean() - df.loc[~km, 'DEP'].mean():+.3f}, "
                     f"one-sided MW p = {p:.1e}")
        lines.append(f"and they express more UGDH: delta "
                     f"{df.loc[km, 'UGDH'].mean() - df.loc[~km, 'UGDH'].mean():+.3f}, "
                     f"one-sided MW p = {pu:.1e}")
    else:
        lines.append("KEAP1-mutant group too small to test.")
    lines.append("")

    # cross-tab: does UGDH-high just mean KEAP1-mutant?
    hi = df["UGDH"] >= df["UGDH"].quantile(2 / 3)
    table = pd.crosstab(hi.rename("UGDH high third"), km.rename("KEAP1 mutant"))
    lines.append("Cross-tab, UGDH-high third against KEAP1 status:")
    lines.append("")
    lines.append("```")
    lines.append(table.to_string())
    lines.append("```")
    lines.append("")
    both = hi & km
    lines.append(f"lines that are both UGDH-high and KEAP1-mutant: {int(both.sum())} of "
                 f"{int(hi.sum())} UGDH-high")
    if both.sum() >= 3:
        lines.append(f"their mean dependency: {df.loc[both, 'DEP'].mean():+.3f}; "
                     f"UGDH-high but KEAP1-WT: "
                     f"{df.loc[hi & ~km, 'DEP'].mean():+.3f} (n={int((hi & ~km).sum())})")
    lines.append("")

    path = os.path.join(OUT, "cut_test.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
