#!/usr/bin/env python3
"""The two LUAD claims, put through the same nulls that killed DOCK5.

Part A. UXS1 is more essential in LUAD than in other lineages. The observed
number is delta -0.349 (mean -0.633 against -0.284). That was reported as a
comparison, never tested against the possibility that the most extreme gene in a
shuffled split looks about the same. Same test as for PAAD: shuffle the lineage
labels 2000 times and record the best gene in each shuffle.

Part B. UGDH expression predicts UXS1 dependency at rho -0.591. Pass 9b tested
that against a 593-gene panel that did not contain UGDH. This recomputes the
correlation for every gene in that panel plus UGDH on the same lines, so UGDH
gets a rank instead of an anecdote, plus a permutation p from shuffling the
dependency values across lines.

    python3 luad_null.py
"""
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
DEP = os.path.join(HERE, "..", "dock", "depmap")
OUT = os.path.join(HERE, "..", "out")

LINEAGE = "LUAD"
N_SHUFFLE = 2000
N_PERM_RHO = 20000
SEED = 17


def load_matrix():
    df = pd.read_csv(os.path.join(DATA, "CRISPRGeneEffect_24Q4.csv"),
                     index_col=0, low_memory=False)
    df.columns = [re.sub(r"\s*\(\d+\)$", "", c) for c in df.columns]
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    ids = set(model.loc[model["OncotreeCode"] == LINEAGE, "ModelID"].astype(str))
    mask = df.index.astype(str).isin(ids)
    return df, mask


def part_a(lines):
    df, mask = load_matrix()
    genes = np.array(df.columns)
    X = np.nan_to_num(df.values.astype(np.float32), nan=0.0)
    V = (~np.isnan(df.values)).astype(np.float32)
    n, g = X.shape
    n_sel = int(mask.sum())

    tot, tot_v = X.sum(0), V.sum(0)
    sel, sel_v = X[mask].sum(0), V[mask].sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        obs = sel / sel_v - (tot - sel) / (tot_v - sel_v)
    obs = np.where(np.isfinite(obs), obs, np.nan)

    j = int(np.where(genes == "UXS1")[0][0])
    d = obs[j]
    pct = 100.0 * np.nansum(obs < d) / np.isfinite(obs).sum()

    lines.append("PART A. Is UXS1 selective in LUAD beyond chance?")
    lines.append(f"  {n_sel} LUAD lines, {n - n_sel} others, {g} genes")
    lines.append(f"  UXS1 delta {d:+.4f} ({pct:.1f}th percentile of all genes)")

    rng = np.random.default_rng(SEED)
    mins = np.empty(N_SHUFFLE)
    idx = np.arange(n)
    for k in range(N_SHUFFLE):
        pick = rng.choice(idx, size=n_sel, replace=False)
        m = np.zeros(n, dtype=bool)
        m[pick] = True
        s, sv = X[m].sum(0), V[m].sum(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            dl = s / sv - (tot - s) / (tot_v - sv)
        dl = np.where(np.isfinite(dl), dl, np.inf)
        mins[k] = dl.min()

    p_fw = float((mins <= d).mean())
    lines.append(f"  best-by-chance over all genes: median {np.median(mins):+.4f}, "
                 f"most extreme {mins.min():+.4f}")
    lines.append(f"  family-wise p = {p_fw:.4f}"
                 + (" (0 of %d shuffles; floor 1/%d)" % (N_SHUFFLE, N_SHUFFLE)
                    if p_fw == 0 else ""))
    lines.append(f"  shuffles where the best gene was at least as selective as "
                 f"UXS1: {int((mins <= d).sum())}")
    lines.append("")
    return d, p_fw


def part_b(lines):
    panel = pd.read_csv(os.path.join(DEP, "null_matrix.csv"), index_col=0)
    extra = pd.read_csv(os.path.join(DEP, "expr_subset.csv"), index_col=0)
    gene_eff = pd.read_csv(os.path.join(DEP, "uxs1_gene_effect.csv"), index_col=0)

    dep = gene_eff["UXS1"]
    expr = panel.join(extra[["UGDH"]], how="inner")
    expr = expr.join(dep.rename("DEP"), how="inner")
    # Only the column actually being correlated has to be complete. A blanket
    # dropna() over 601 columns kept 14 of 53 lines, because almost every line
    # is missing at least one gene. corrwith handles the rest pairwise.
    expr = expr[expr["DEP"].notna() & expr["UGDH"].notna()]
    print(f"  panel rows kept: {len(expr)}")

    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    luad = set(model.loc[model["OncotreeCode"] == LINEAGE, "ModelID"].astype(str))
    expr = expr[expr.index.astype(str).isin(luad)]
    n = len(expr)
    if n < 20:
        sys.exit(f"ERROR: only {n} LUAD lines with expression and dependency")

    y = expr.pop("DEP")
    rho = expr.corrwith(y, method="spearman")
    r_obs = rho["UGDH"]
    rank = int((rho < r_obs).sum()) + 1

    lines.append("PART B. Is UGDH special, or just the best of many?")
    lines.append(f"  {n} LUAD lines, {len(rho)} genes (panel plus UGDH)")
    lines.append(f"  UGDH rho {r_obs:+.3f}  rank {rank} of {len(rho)}")
    lines.append(f"  genes with rho at least as negative: "
                 f"{int((rho <= r_obs).sum())}")

    top = rho.sort_values().head(6)
    for g, v in top.items():
        lines.append(f"    {g:10s} {v:+.3f}")

    rng = np.random.default_rng(SEED)
    x = expr["UGDH"].values
    null = np.empty(N_PERM_RHO)
    for k in range(N_PERM_RHO):
        null[k] = spearmanr(x, rng.permutation(y.values))[0]
    p_perm = float((null <= r_obs).mean())
    lines.append(f"  permutation p (dependency shuffled, {N_PERM_RHO} draws): "
                 f"{'< ' + format(1.0 / N_PERM_RHO, '.1e') if p_perm == 0 else format(p_perm, '.4f')}")
    # When no permutation beats the observation the reported bound is
    # genes/draws, not draws/draws: 602/20000 = 0.030, not 5e-05. The first
    # version printed the uncorrected floor, which understated it by 600x.
    bound = len(rho) / N_PERM_RHO
    p_eff = f"< {bound:.3f}" if p_perm == 0 else f"{min(1.0, p_perm * len(rho)):.3f}"
    lines.append(f"  Bonferroni over {len(rho)} genes: p < {bound:.3f}"
                 if p_perm == 0 else
                 f"  Bonferroni over {len(rho)} genes: p = {p_eff}")
    lines.append("")
    return r_obs, rank, len(rho), p_perm


def main():
    lines = [f"{LINEAGE} null tests (permutation, not rank tests)", ""]
    d, p_fw = part_a(lines)
    r_obs, rank, n_genes, p_perm = part_b(lines)

    lines += [
        "How to read it:",
        "  Part A answers whether the lineage difference is bigger than the best",
        "  gene that a shuffled split produces. Part B answers whether UGDH is",
        "  special among genes, which is different from being correlated.",
    ]

    path = os.path.join(OUT, "luad_null.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
