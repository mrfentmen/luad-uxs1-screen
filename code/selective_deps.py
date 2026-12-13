#!/usr/bin/env python3
"""Selective CRISPR dependencies of LUAD cell lines vs every other lineage.

Usage:
  python3 selective_deps.py                 # LUAD, as originally written
  python3 selective_deps.py PAAD            # any OncotreeCode
  python3 selective_deps.py GBM --min-lines 10

Inputs (in ../data):
  CRISPRGeneEffect_24Q4.csv  Chronos gene effect, rows=ModelID, cols="GENE (entrez)"
  Model_24Q4.csv             lineage per model (OncotreeCode), stripped names
Output (in ../out):
  <lineage>_selective_dependencies.csv

Method, in plain words:
  1. Average the gene effect across LUAD lines and across all non-LUAD lines.
  2. A gene is a candidate if LUAD lines are hit hard, other lineages are not.
  3. Drop genes that kill everything (common essentials) -- those are not targets.
  4. Report effect size, prevalence, and a Mann-Whitney test with FDR correction.

Reading the score: Chronos effect is roughly log2 fold change of cell count.
  0    = no effect
 -0.5   = likely dependent
 -1.0   = strongly dependent (common-essential territory)
"""
import argparse
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "..", "out")
os.makedirs(OUT, exist_ok=True)

EFFECT = os.path.join(DATA, "CRISPRGeneEffect_24Q4.csv")
MODEL = os.path.join(DATA, "Model_24Q4.csv")

# One lineage-appropriate positive control each: the dependency that MUST show
# up if the matrix is being read correctly. Paired with the driver mutation the
# line is known for, not with what we hope to find.
KNOWN = {
    "LUAD": [("HCC827", "EGFR"), ("PC14", "EGFR"), ("NCIH3122", "ALK"),
             ("HCC78", "ROS1"), ("NCIH2228", "ALK")],
    "PAAD": [("PANC1", "KRAS"), ("ASPC1", "KRAS"), ("MIAPACA2", "KRAS"),
             ("CAPAN1", "KRAS"), ("SU8686", "KRAS")],
    "GBM": [("U87MG", "EGFR"), ("A172", "EGFR")],
    "COADREAD": [("SW403", "KRAS"), ("HCT116", "KRAS"), ("SW620", "KRAS")],
    "OV": [("OVCAR3", "BRCA2"), ("COV318", "ARID1A")],
    "BRCA": [("MDAMB231", "CDK4"), ("MDAMB468", "EGFR")],
}

# Thresholds, stated once so they can be argued with.
DEP = -0.5        # call a line "dependent" at or below this
MIN_LUAD_PCT = 0.25   # at least this share of LUAD lines must be dependent
MAX_REST_PCT = 0.20   # at most this share of other lineages may be dependent
ESSENTIAL_CUT = -0.4  # if the average other lineage is this low, gene kills everything
MIN_LUAD_MEAN = -0.30 # LUAD average must be at least this negative


def bh_fdr(p):
    """Benjamini-Hochberg q-values."""
    p = np.asarray(p, dtype=float)
    n = p.size
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    q = np.empty(n)
    q[order] = np.clip(ranked, 0, 1)
    return q


def lineage_ids(lineage, min_lines):
    """ModelIDs whose OncotreeCode is exactly `lineage`.

    Exact code, not OncotreePrimaryDisease: for LUAD the primary-disease field
    says "Non-Small Cell Lung Cancer" and using it would pull in squamous lines.
    The same trap applies to every lineage, so this is the only filter.
    """
    model = pd.read_csv(MODEL, low_memory=False)
    col = "OncotreeCode" if "OncotreeCode" in model.columns else None
    if col is None:
        sys.exit("ERROR: Model table has no OncotreeCode column")
    ids = set(model.loc[model[col] == lineage, "ModelID"].astype(str))
    if len(ids) < min_lines:
        sys.exit(f"ERROR: only {len(ids)} models carry OncotreeCode {lineage}"
                 f" (min {min_lines}). Try a different code.")
    return ids, model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lineage", nargs="?", default="LUAD")
    ap.add_argument("--min-lines", type=int, default=10)
    args = ap.parse_args()
    lineage = args.lineage.upper()

    print("loading gene effect matrix ...")
    df = pd.read_csv(EFFECT, index_col=0, low_memory=False)
    df.columns = [re.sub(r"\s*\(\d+\)$", "", c) for c in df.columns]
    print(f"matrix: {df.shape[0]} models x {df.shape[1]} genes")

    ids, model = lineage_ids(lineage, args.min_lines)
    mask = df.index.astype(str).isin(ids)
    n_luad = int(mask.sum())
    n_rest = int((~mask).sum())
    print(f"{lineage} lines in matrix: {n_luad}   other lines: {n_rest}")
    if n_luad == 0:
        sys.exit(f"ERROR: no {lineage} ModelIDs matched the matrix index")

    luad_df = df[mask]
    rest_df = df[~mask]

    luad_mean = luad_df.mean()
    rest_mean = rest_df.mean()
    pct_luad = (luad_df <= DEP).mean()
    pct_rest = (rest_df <= DEP).mean()

    # Column names are lineage-neutral on purpose. The first version wrote
    # "luad_mean" into every output, which is a trap for anyone reading a PAAD
    # or GBM table later.
    res = pd.DataFrame({
        "gene": df.columns,
        "lineage_mean": luad_mean.values,
        "rest_mean": rest_mean.values,
        "delta": (luad_mean - rest_mean).values,
        "pct_lineage_dep": pct_luad.values,
        "pct_rest_dep": pct_rest.values,
    })
    res["n_lineage_dep"] = (res["pct_lineage_dep"] * n_luad).round().astype(int)

    # --- positive control: does the matrix contain real, known signal? ---
    print(f"\n--- POSITIVE CONTROL ({lineage}) ---")
    if lineage not in KNOWN:
        print(f"  no control pair defined for {lineage}; define one in KNOWN")
        print("  a screen with no positive control is a screen you cannot trust")
        sys.exit(1)
    name2id = {}
    for _, r in model.iterrows():
        for key in ("StrippedCellLineName", "CellLineName"):
            v = str(r.get(key, "")).upper().strip()
            if v and v != "NAN":
                name2id.setdefault(v, []).append(r["ModelID"])
    controls = KNOWN[lineage]
    for line, gene in controls:
        ids = [i for i in name2id.get(line.upper(), []) if i in df.index]
        if gene not in df.columns or not ids:
            print(f"  {line:10s} -> {gene:5s} not found in matrix")
            continue
        vals = df.loc[ids, gene]
        print(f"  {line:10s} -> {gene:5s} effect "
              f"{', '.join(f'{v:+.2f}' for v in vals.values)}")

    # --- selection ---
    ess = res["rest_mean"] <= ESSENTIAL_CUT
    sel = res[
        (~ess)
        & (res["lineage_mean"] <= MIN_LUAD_MEAN)
        & (res["pct_lineage_dep"] >= MIN_LUAD_PCT)
        & (res["pct_rest_dep"] <= MAX_REST_PCT)
    ].copy()

    print(f"\ncommon essentials dropped: {int(ess.sum())}")
    print(f"candidate selective dependencies: {len(sel)}")

    if len(sel):
        try:
            from scipy.stats import mannwhitneyu

            p = []
            for g in sel["gene"]:
                a = luad_df[g].dropna().values
                b = rest_df[g].dropna().values
                if len(a) < 3 or len(b) < 3:
                    p.append(1.0)
                    continue
                try:
                    p.append(float(mannwhitneyu(a, b, alternative="less").pvalue))
                except ValueError:
                    p.append(1.0)
            sel["p_value"] = p
            sel["q_value"] = bh_fdr(p)
        except ImportError:
            print("scipy not installed - skipping p-values")
            sel["p_value"] = np.nan
            sel["q_value"] = np.nan

        sel = sel.sort_values("delta")
        cols = ["gene", "delta", "lineage_mean", "rest_mean", "pct_lineage_dep",
                "pct_rest_dep", "n_lineage_dep"]
        if "q_value" in sel:
            cols += ["p_value", "q_value"]
        sel = sel[cols]

        path = os.path.join(OUT, f"{lineage.lower()}_selective_dependencies.csv")
        sel.to_csv(path, index=False, float_format="%.4g")
        print(f"\nwrote {path}  ({len(sel)} rows)")

        print(f"\n--- TOP 25 BY SELECTIVITY (delta = {lineage} minus others) ---")
        show = sel.head(25).copy()
        for c in ["delta", "lineage_mean", "rest_mean"]:
            show[c] = show[c].round(3)
        for c in ["pct_lineage_dep", "pct_rest_dep"]:
            show[c] = (show[c] * 100).round(0)
        if "q_value" in show:
            show["q_value"] = show["q_value"].apply(
                lambda v: f"{v:.2e}" if pd.notna(v) else "NA")
        print(show.to_string(index=False))
    else:
        print("no genes passed the filters")


if __name__ == "__main__":
    main()
