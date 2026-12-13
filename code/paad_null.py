#!/usr/bin/env python3
"""Is DOCK5's PAAD selectivity beyond what any gene gets from chance?

DOCK5 came first in the PAAD screen with delta -0.380. That number was produced by
comparing 45 pancreatic lines against 1,133 others, and it was selected as the
largest out of 17,916 genes. Both of those make it look stronger than it is.

A Mann-Whitney q-value does not fix this: it tests one gene at a time, while the
gene we are asking about was chosen because it was the most extreme.

So this does the test the selection actually requires. Shuffle the lineage labels
2000 times, recompute delta for every gene, and record the most extreme gene in
each shuffle. The observed DOCK5 delta is then compared against that distribution
of best-by-chance. That is a family-wise test over all genes, which is what the
selection step demands.

Also reported: DOCK5's percentile in the real delta distribution, and the top ten
genes, so the reader can see the shape of the list.

    python3 paad_null.py
"""
import csv
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "..", "out")

LINEAGE = "PAAD"
N_SHUFFLE = 2000
SEED = 13
TARGET = "DOCK5"


def main():
    df = pd.read_csv(os.path.join(DATA, "CRISPRGeneEffect_24Q4.csv"),
                     index_col=0, low_memory=False)
    df.columns = [re.sub(r"\s*\(\d+\)$", "", c) for c in df.columns]
    model = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    ids = set(model.loc[model["OncotreeCode"] == LINEAGE, "ModelID"].astype(str))
    mask = df.index.astype(str).isin(ids)

    genes = np.array(df.columns)
    if TARGET not in genes:
        sys.exit(f"ERROR: {TARGET} not in the matrix")
    ti = int(np.where(genes == TARGET)[0][0])

    X = np.nan_to_num(df.values.astype(np.float32), nan=0.0)
    V = (~np.isnan(df.values)).astype(np.float32)
    n, g = X.shape
    n_genes = g          # the candidate loop below reuses `g` as a gene name
    n_sel = int(mask.sum())
    print(f"matrix {n} models x {g} genes; {LINEAGE} {n_sel} lines")

    tot = X.sum(axis=0)
    tot_v = V.sum(axis=0)
    sel = X[mask].sum(axis=0)
    sel_v = V[mask].sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        obs = sel / sel_v - (tot - sel) / (tot_v - sel_v)
    obs = np.where(np.isfinite(obs), obs, np.nan)

    d = obs[ti]
    pct = 100.0 * (obs < d).mean()
    print(f"{TARGET} delta {d:+.4f}  ({pct:.1f}th percentile, most selective "
          f"is 0th)")

    order = np.argsort(obs)
    print("\ntop 10 by selectivity in the real data:")
    for j in order[:10]:
        print(f"  {genes[j]:10s} {obs[j]:+.4f}")

    rng = np.random.default_rng(SEED)
    print(f"\n{N_SHUFFLE} label shuffles ...")
    mins = np.empty(N_SHUFFLE)
    target_null = np.empty(N_SHUFFLE)
    idx = np.arange(n)
    for k in range(N_SHUFFLE):
        pick = rng.choice(idx, size=n_sel, replace=False)
        m = np.zeros(n, dtype=bool)
        m[pick] = True
        s = X[m].sum(axis=0)
        sv = V[m].sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            dl = s / sv - (tot - s) / (tot_v - sv)
        dl = np.where(np.isfinite(dl), dl, np.inf)
        mins[k] = dl.min()
        target_null[k] = dl[ti]

    p_fw = float((mins <= d).mean())
    print(f"\nbest-by-chance over all {g} genes, {N_SHUFFLE} shuffles:")
    print(f"  mean {mins.mean():+.4f}   median {np.median(mins):+.4f}   "
          f"most extreme {mins.min():+.4f}")
    print(f"  shuffles where the best gene was at least as selective as "
          f"{TARGET}: {int((mins <= d).sum())}")
    print(f"  family-wise p = {p_fw:.4f}"
          + ("  (none observed; the resolution floor is 1/%d)" % N_SHUFFLE
             if p_fw == 0 else ""))

    p_t = float((target_null <= d).mean())
    print(f"\n{TARGET} alone under shuffling: p = {p_t:.4f}")

    # Every candidate, not just the winner. A candidate list is only worth
    # reading if more than its first entry survives the same test.
    cand_path = os.path.join(OUT, f"{LINEAGE.lower()}_selective_dependencies.csv")
    cand = None
    if os.path.exists(cand_path):
        cand = pd.read_csv(cand_path)
    cand_summary = []
    if cand is not None and "gene" in cand.columns:
        gidx = {g: j for j, g in enumerate(genes)}
        rows = []
        for _, r in cand.iterrows():
            j = gidx.get(r["gene"])
            if j is None:
                continue
            delta = obs[j]
            rows.append((r["gene"], delta, float((mins <= delta).mean()),
                         float((target_null <= delta).mean())))
        rows.sort(key=lambda t: t[1])
        print(f"\nall {len(rows)} candidates, family-wise p from the same shuffles:")
        print(f"{'gene':>10} {'delta':>8} {'p_fw':>7} {'p_gene':>7}")
        for g, dl, pfw, pg in rows[:12]:
            print(f"{g:>10} {dl:+8.4f} {pfw:7.3f} {pg:7.3f}")
        surv = [r for r in rows if r[2] < 0.05]
        print(f"\ncandidates with family-wise p < 0.05: {len(surv)}")
        if surv:
            for g, dl, pfw, pg in surv:
                print(f"  {g}: delta {dl:+.3f}, p_fw {pfw:.3f}")
        with open(os.path.join(OUT, f"{LINEAGE.lower()}_null_candidates.csv"),
                  "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["gene", "delta", "p_familywise", "p_gene_alone"])
            for g, dl, pfw, pg in rows:
                w.writerow([g, f"{dl:.4f}", f"{pfw:.4f}", f"{pg:.4f}"])
        cand_summary.append("")
        cand_summary.append(f"candidates tested: {len(rows)}; "
                            f"with family-wise p < 0.05: {len(surv)}")
        for g, dl, pfw, pg in sorted(rows, key=lambda t: t[2])[:10]:
            cand_summary.append(f"  {g:10s} delta {dl:+.4f}  p_fw {pfw:.3f}  "
                                f"p_gene {pg:.3f}")

    lines = list(cand_summary)
    lines += [
        f"{LINEAGE} selectivity null test (permutation, not a rank test)",
        f"",
        f"lines: {n_sel} {LINEAGE}, {n - n_sel} others; genes {n_genes}",
        f"shuffles: {N_SHUFFLE}, seed {SEED}",
        f"",
        f"{TARGET} observed delta {d:+.4f} ({pct:.1f}th percentile)",
        f"{TARGET} alone under shuffling: p {p_t:.4f}",
        f"family-wise p (best of all {n_genes} genes per shuffle): "
        f"{p_fw:.4f}" + (" (0 observed, floor 1/%d)" % N_SHUFFLE if p_fw == 0 else ""),
        f"",
        "null distribution of the best gene per shuffle:",
        f"  mean {mins.mean():+.4f}  median {np.median(mins):+.4f}  "
        f"5th pct {np.percentile(mins, 5):+.4f}  min {mins.min():+.4f}",
        f"",
        "top 10 genes in the real data:",
    ]
    for j in order[:10]:
        lines.append(f"  {genes[j]:10s} {obs[j]:+.4f}")
    lines += [
        "",
        "How to read it:",
        "  The single-gene p is not the right number, because DOCK5 was picked as",
        "  the most extreme of 17,916 genes. The family-wise p is the one that",
        "  accounts for that selection. If it is large, DOCK5 is the luckiest gene",
        "  in a screen that produces a luckiest gene every time it runs.",
    ]
    path = os.path.join(OUT, "paad_null.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
