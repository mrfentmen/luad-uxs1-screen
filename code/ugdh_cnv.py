#!/usr/bin/env python3
"""Is UGDH copy number a better patient-selection marker than UGDH mRNA?

The current biomarker is UGDH transcript: rho -0.591 against UXS1 dependency, and
the UGDH-high third is far more dependent than the low third (p = 0.001). Two
things could beat it as a test a pathologist can actually order.

1. UGDH copy number. Amplification is what a FISH or a CNV panel reports, and it
   is upstream of the transcript, so if the mechanism is "more UGDH protein makes
   more UDPGA" then CN should carry the signal too and be more stable than mRNA.

2. UGDH protein. Cannot be tested here, and the reason is worth writing down:
   DepMap has no cell-line proteomics in the 24Q4 release, and CPTAC is tumour
   tissue with no CRISPR dependency attached. No public dataset contains both,
   so "does protein predict dependency" is unanswerable with what exists.

So this tests copy number, and uses mRNA as the yardstick it has to beat.

    python3 ugdh_cnv.py
"""
import os
import re

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
DEP = os.path.join(HERE, "..", "dock", "depmap")
OUT = os.path.join(HERE, "..", "out")

LINEAGE = "LUAD"
N_PERM = 5000
SEED = 31


def load_cn():
    """Read the ModelID column and the UGDH column, and nothing else.

    The file is 239 MB with 36,700 columns, so a full read is wasteful. Positional
    usecols is deliberate: naming the UGDH column and passing index_col=0 makes
    pandas consume that same column as the index, which silently returns zero
    columns. That failure looked like a missing column for ten minutes.
    """
    path = os.path.join(DATA, "OmicsAbsoluteCNGene.csv")
    with open(path) as fh:
        header = fh.readline().rstrip("\r\n").split(",")
    ugdh = next((c for c in header if c.startswith("UGDH (")), None)
    if ugdh is None:
        ugdh = next((c for c in header if c.startswith("UGDH")), None)
    if ugdh is None:
        raise SystemExit("ERROR: no UGDH column in the copy-number matrix")
    pos = header.index(ugdh)
    df = pd.read_csv(path, usecols=[0, pos], header=0)
    df.columns = ["ModelID", "CN"]
    df = df.set_index("ModelID")
    df.index = df.index.astype(str)
    return df["CN"]


def main():
    cn = load_cn().dropna()
    eff = pd.read_csv(os.path.join(DEP, "uxs1_gene_effect.csv"),
                      index_col=0).iloc[:, 0].dropna()
    eff.index = eff.index.astype(str)
    expr = pd.read_csv(os.path.join(DEP, "expr_subset.csv"), index_col=0)
    expr.index = expr.index.astype(str)
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    luad = set(model.loc[model["OncotreeCode"] == LINEAGE, "ModelID"].astype(str))

    df = pd.DataFrame({"CN": cn, "DEP": eff, "MRNA": expr["UGDH"]})
    df = df[df.index.isin(luad)].dropna(subset=["CN", "DEP"])
    n = len(df)

    lines = [f"UGDH copy number as a biomarker, {LINEAGE}", ""]
    lines.append(f"LUAD lines with copy number and dependency: {n}")

    r_mrna, p_mrna = spearmanr(df["MRNA"], df["DEP"], nan_policy="omit")
    r_cn, p_cn = spearmanr(df["CN"], df["DEP"])
    r_cn_mrna, p_cm = spearmanr(df["CN"], df["MRNA"], nan_policy="omit")

    lines.append("")
    lines.append("| comparison | rho | p |")
    lines.append("|---|---:|---:|")
    lines.append(f"| UGDH mRNA vs UXS1 dependency | {r_mrna:+.3f} | {p_mrna:.2e} |")
    lines.append(f"| UGDH copy number vs dependency | {r_cn:+.3f} | {p_cn:.2e} |")
    lines.append(f"| UGDH copy number vs mRNA (sanity) | {r_cn_mrna:+.3f} | {p_cm:.2e} |")

    # Tertiles are wrong here and the first version used them. Absolute copy
    # number is discrete: most lines sit at exactly 2, so the 1/3 quantile IS 2
    # and "<= q1" swept in 30 of 40 lines while ">= q2" swept in 29. A split that
    # reports 30 + 29 out of 40 is not a split. Use a fixed gain threshold, and
    # report the distribution so the degeneracy is visible.
    vals = np.round(df["CN"].to_numpy(), 2)
    uniq, counts = np.unique(vals, return_counts=True)
    top = sorted(zip(counts, uniq), reverse=True)[:4]
    lines.append("")
    lines.append("CN distribution: median %.2f, min %.2f, max %.2f; "
                 "most common values %s"
                 % (np.median(vals), vals.min(), vals.max(),
                    ", ".join(f"{v:.2f} (n={c})" for c, v in top)))
    lines.append(f"lines above 2.5 copies: {int((vals > 2.5).sum())}; "
                 f"above 3: {int((vals > 3).sum())}")

    gain = df["CN"] > 2.5
    low = df.loc[~gain, "DEP"]
    high = df.loc[gain, "DEP"]
    diff = (high.mean() - low.mean()) if len(high) and len(low) else float("nan")

    rng = np.random.default_rng(SEED)
    dep = df["DEP"].to_numpy()
    v = df["CN"].to_numpy()
    null = np.empty(N_PERM)
    for k in range(N_PERM):
        p = rng.permutation(v)
        g = p > 2.5
        if g.sum() and (~g).sum():
            null[k] = dep[g].mean() - dep[~g].mean()
        else:
            null[k] = 0.0
    p_perm = float((null <= diff).mean()) if np.isfinite(diff) else float("nan")

    lines.append("")
    lines.append(f"no gain (<= 2.5 copies), n={len(low)}: dependency {low.mean():+.3f}"
                 if len(low) else "no gain group: empty")
    lines.append(f"gain    (> 2.5 copies), n={len(high)}: dependency {high.mean():+.3f}"
                 if len(high) else "gain group: empty - copy number cannot split these lines")
    lines.append(f"difference {diff:+.3f}; shuffle p {p_perm:.4f}"
                 + (" (< 1/%d)" % N_PERM if p_perm == 0 else ""))
    lines.append("")

    better = "copy number" if abs(r_cn) > abs(r_mrna) else "mRNA"
    lines.append(f"Stronger single marker by |rho|: {better}")
    lines.append("")
    lines.append("Protein cannot be tested this way: DepMap 24Q4 has no cell-line")
    lines.append("proteomics, and CPTAC is tumours without CRISPR dependency.")
    lines.append("That is a data gap, not a negative result.")

    path = os.path.join(OUT, "ugdh_cnv.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
