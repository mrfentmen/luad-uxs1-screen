"""Pull a few gene columns out of the 507 MB DepMap expression matrix.

The matrix is rows = cell lines, columns = "SYMBOL (EntrezID)", values =
log2(TPM + 1). Same streaming rule as depmap_strip.py: one pass, never stored.

Three genes matter here:

  UGDH  makes UDPGA, the substrate UXS1 removes
  UXS1  the target
  UGP2  upstream of UGDH, so it is the other half of the flux argument

If the 2026 paper's model is right - cells with high UGDH flux need UXS1 to
survive - then UGDH expression should predict how much a line depends on UXS1.
That is a testable claim with public data, so it gets tested.

    curl -sL $URL | GENE_LIST=UGDH,UXS1,UGP2 python3 depmap_expr.py
"""
import csv
import os
import sys

OUT = os.environ.get("EXPR_OUT", "depmap/expr_subset.csv")
WANT = os.environ.get("GENE_LIST", "UGDH,UXS1,UGP2").split(",")


def main():
    rd = csv.reader(sys.stdin)
    header = next(rd)
    names = [h.split(" ")[0] for h in header]

    idx = {}
    for g in WANT:
        if g in names:
            idx[g] = names.index(g)
        else:
            print(f"warning: {g} not in header", file=sys.stderr)
    if not idx:
        sys.exit("none of the requested genes are present")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n = 0
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ModelID"] + list(idx))
        for row in rd:
            if len(row) != len(header):
                continue
            w.writerow([row[0]] + [row[idx[g]] for g in idx])
            n += 1

    print(f"wrote {n} cell lines x {len(idx)} genes to {OUT}")
    for g in idx:
        print(f"  {g} <- column {idx[g]} ({header[idx[g]]})")


if __name__ == "__main__":
    main()
