"""Build an empirical null for "does UGDH expression predict dependency on X?".

Pass 9 found UGDH expression correlates with UXS1 dependency at rho -0.591 in
LUAD lines. The obvious objection: high UGDH may simply mark lines that are
broadly more dependent on everything, and then any gene would show the same
correlation.

The way to settle that is not another hand-picked control. It is the whole
distribution: take a few hundred genes at random, compute the same correlation
for each, and ask where UXS1 sits in that distribution. If UXS1 is at the 50th
percentile, pass 9 was measuring a global effect. If it is in the tail, the
correlation is specific.

This script streams the 429 MB gene-effect matrix once and keeps a random panel
plus UXS1.

    curl -sL $URL | NPANEL=600 python3 depmap_null.py
"""
import csv
import os
import random
import sys

OUT = os.environ.get("NULL_OUT", "depmap/null_matrix.csv")
NPANEL = int(os.environ.get("NPANEL", "600"))
SEED = int(os.environ.get("SEED", "11"))
TARGET = "UXS1"


def main():
    rd = csv.reader(sys.stdin)
    header = next(rd)
    names = [h.split(" ")[0] for h in header]

    if TARGET not in names:
        sys.exit(f"{TARGET} not in header; refusing to guess a column")

    pool = [j for j in range(1, len(header)) if names[j] != TARGET]
    rng = random.Random(SEED)
    pick = sorted(rng.sample(pool, min(NPANEL, len(pool))))
    cols = [names.index(TARGET)] + pick

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n = 0
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ModelID"] + [names[j] for j in cols])
        for row in rd:
            if len(row) != len(header):
                continue
            w.writerow([row[0]] + [row[j] for j in cols])
            n += 1

    print(f"wrote {n} cell lines x {len(cols)} genes to {OUT}")
    print(f"  target {TARGET} + {len(pick)} random genes (seed {SEED})")


if __name__ == "__main__":
    main()
