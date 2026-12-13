#!/usr/bin/env python3
"""Replicate the two surviving hits in an independent DepMap release.

The claim is that UGDH expression predicts UXS1 dependency in LUAD and in
intrahepatic cholangiocarcinoma, and nowhere else after correction. That was
measured in DepMap 24Q4. DepMap 26Q3 is a later release: new screens, some new
lines, reprocessed with the same Chronos method. It is not a different cohort, but
it is an independent measurement, and a result that only exists in one release is
a result about that release.

This reads only two columns out of a 447 MB matrix: the model id and UXS1. The
24Q4 model table supplies the cancer type, because the 26Q3 releases on figshare
are split into parameter files and the model table lives elsewhere. Lines added
since 24Q4 therefore drop out, which is stated in the output rather than hidden.

    python3 replicate_26q3.py
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
DEP = os.path.join(HERE, "..", "dock", "depmap")
OUT = os.path.join(HERE, "..", "out")

MATRIX = os.path.join(DATA, "gene_effect_26Q3.csv")
BASE = {"LUAD": -0.591, "IHCH": -0.641}


def load_uxs1(path):
    with open(path) as fh:
        header = fh.readline().rstrip("\r\n").split(",")
    pos = next((i for i, c in enumerate(header) if c.startswith("UXS1 (")), None)
    if pos is None:
        raise SystemExit("ERROR: no UXS1 column in the 26Q3 matrix")
    df = pd.read_csv(path, usecols=[0, pos], header=0)
    df.columns = ["ModelID", "DEP"]
    df = df.set_index("ModelID")
    df.index = df.index.astype(str)
    return pd.to_numeric(df["DEP"], errors="coerce").dropna()


def main():
    if not os.path.exists(MATRIX):
        raise SystemExit(f"ERROR: missing {MATRIX} (figshare file 72158995)")

    dep = load_uxs1(MATRIX)
    expr = pd.read_csv(os.path.join(DEP, "expr_subset.csv"), index_col=0)
    expr.index = expr.index.astype(str)
    expr.columns = [c.strip() for c in expr.columns]
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    code = model.set_index(model["ModelID"].astype(str))["OncotreeCode"]

    df = pd.DataFrame({"DEP": dep, "UGDH": expr["UGDH"]})
    df["TYPE"] = code.reindex(df.index)
    df = df.dropna(subset=["DEP", "UGDH", "TYPE"])

    lines = ["Replication in DepMap 26Q3", ""]
    lines.append(f"lines with both a 26Q3 dependency and UGDH expression: {len(df)}")
    lines.append("(cancer type from the 24Q4 model table; lines new since 24Q4 drop out)")
    lines.append("")
    lines.append("| type | n 24Q4 | rho 24Q4 | n 26Q3 | rho 26Q3 | split delta | MW p |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")

    for t in ("LUAD", "IHCH"):
        sub = df[df["TYPE"] == t]
        if len(sub) < 8:
            lines.append(f"| {t} | – | {BASE[t]:+.3f} | {len(sub)} | too few | – | – |")
            continue
        rho, _ = spearmanr(sub["UGDH"], sub["DEP"])
        hi = sub[sub["UGDH"] > sub["UGDH"].median()]["DEP"]
        lo = sub[sub["UGDH"] <= sub["UGDH"].median()]["DEP"]
        _, p = mannwhitneyu(hi, lo, alternative="less")
        agree = "agrees" if abs(rho - BASE[t]) < 0.2 else "does not agree"
        lines.append(f"| {t} | {'53' if t == 'LUAD' else '22'} | {BASE[t]:+.3f} | "
                     f"{len(sub)} | **{rho:+.3f}** | {hi.mean() - lo.mean():+.3f} | "
                     f"{p:.1e} |")
        lines.append("")
        lines.append(f"  {t}: {agree} with 24Q4 (tolerance 0.2 in rho).")

    # a type that did not survive before should stay flat, or the whole exercise
    # is measuring release noise rather than biology
    lines.append("")
    lines.append("Control types that did not survive correction in 24Q4:")
    lines.append("")
    lines.append("| type | n | rho 26Q3 |")
    lines.append("|---|---:|---:|")
    for t in ("LUSC", "BRCA", "MEL"):
        sub = df[df["TYPE"] == t]
        if len(sub) >= 8:
            rho, _ = spearmanr(sub["UGDH"], sub["DEP"])
            lines.append(f"| {t} | {len(sub)} | {rho:+.3f} |")

    path = os.path.join(OUT, "replicate_26q3.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
