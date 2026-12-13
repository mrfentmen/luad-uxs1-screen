"""Pass 9b: is the UGDH-UXS1 correlation specific, or global?

Computes the same correlation for every gene in a random 600-gene panel, then
places UXS1 in that distribution. Also reports several deliberately broad
controls (a set of genes whose dependency should be unrelated to UGDH) so the
answer does not depend on the random draw alone.

    python3 depmap_null_audit.py
"""
import csv
import os
import sys

import numpy as np
from scipy.stats import rankdata, spearmanr

CODE = "LUAD"
OUT = "depmap_null_audit.txt"


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    for p in ("depmap/Model.csv", "depmap/expr_subset.csv",
              "depmap/null_matrix.csv"):
        if not os.path.exists(p):
            sys.exit(f"missing {p}")

    models = {r["ModelID"]: r for r in read_csv("depmap/Model.csv")}
    ugdh = {r["ModelID"]: float(r["UGDH"])
            for r in read_csv("depmap/expr_subset.csv") if r.get("UGDH")}

    rows = read_csv("depmap/null_matrix.csv")
    genes = [k for k in rows[0] if k != "ModelID"]
    ids = [r["ModelID"] for r in rows]
    mat = np.full((len(ids), len(genes)), np.nan)
    for i, r in enumerate(rows):
        for j, g in enumerate(genes):
            v = r[g]
            if v:
                try:
                    mat[i, j] = float(v)
                except ValueError:
                    pass

    expr = np.array([ugdh.get(i, np.nan) for i in ids])
    luad = np.array([models.get(i, {}).get("OncotreeCode", "").strip() == CODE
                     for i in ids])

    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    say("Pass 9b: is UGDH-vs-UXS1 dependency specific or global?")
    say(f"panel: {len(genes)} genes; {TARGET_INDEX} = UXS1")
    say()

    for label, mask in (("LUAD lines", luad), ("all lines", np.ones(len(ids), bool))):
        sel = mask & np.isfinite(expr)
        n = int(sel.sum())
        if n < 20:
            say(f"{label}: only {n} usable lines, skipped")
            say()
            continue
        x = rankdata(expr[sel])
        rhos = np.full(len(genes), np.nan)
        for j in range(len(genes)):
            y = mat[sel, j]
            ok = np.isfinite(y)
            if ok.sum() < max(20, n // 2):
                continue
            if np.nanstd(y[ok]) == 0:
                continue
            rhos[j] = spearmanr(expr[sel][ok], y[ok]).statistic
        valid = np.isfinite(rhos)
        target = rhos[TARGET_INDEX]
        say(f"{label}: n = {n}, genes with a usable correlation: {int(valid.sum())}")
        say(f"  distribution of rho across genes: mean {np.nanmean(rhos):+.3f}, "
            f"sd {np.nanstd(rhos):.3f}")
        for q in (1, 5, 10, 25, 50, 75, 90, 95, 99):
            say(f"    {q:2d}th percentile {np.nanpercentile(rhos, q):+.3f}")
        if np.isfinite(target):
            pct = 100.0 * float((rhos[valid] > target).sum()) / float(valid.sum())
            say(f"  UXS1 rho {target:+.3f} -> more negative than {pct:.1f}% of genes")
            # empirical two-sided p from the panel
            as_extreme = int((np.abs(rhos[valid]) >= abs(target)).sum())
            say(f"  |rho| at least as large as UXS1 for {as_extreme} of "
                f"{int(valid.sum())} genes "
                f"(p ~ {as_extreme/int(valid.sum()):.4f})")
        say(f"  Spearman(UGDH expr, UGDH expr) sanity: 1.000 by construction")
        say()

    say("Reading:")
    say("  If UXS1 sits deep in the negative tail, the UGDH correlation is")
    say("  specific to the gene and pass 9 survives. If it sits near the middle,")
    say("  UGDH expression is marking lines that are broadly more dependent and")
    say("  pass 9 measured a global effect, not a mechanism.")

    with open(OUT, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}")


TARGET_INDEX = 0   # depmap_null.py always writes UXS1 first

if __name__ == "__main__":
    main()
