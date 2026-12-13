"""Pass 9: does UGDH expression predict UXS1 dependency?

The 2026 paper's model is a flux argument: UGDH makes UDPGA, high UGDH means
high UDPGA, and a cell with high UDPGA cannot survive losing UXS1. If that is
the mechanism, UGDH expression should track UXS1 dependency across cell lines.

This is a real test of a published claim with public data, and it can come out
either way. It is also the test that decides whether the target needs a
biomarker before it needs a compound: if UGDH expression predicts dependency,
there is a patient-selection hypothesis; if it does not, then the paper's
"kitchen-sink" framing is not supported by the largest dependency dataset in
existence.

Spearman is used because neither variable is plausibly linear. The p-value is a
permutation test, so no distributional assumption is smuggled in.

    python3 depmap_biomarker.py
"""
import csv
import os
import random
import statistics
import sys

CODE = "LUAD"
OUT = os.environ.get("BIOMARKER_OUT", "depmap_biomarker.txt")
GENE = "UXS1"
NPERM = int(os.environ.get("NPERM", "20000"))


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    if sxx <= 0 or syy <= 0:
        return 0.0
    return sxy / (sxx * syy) ** 0.5


def spearman(xs, ys):
    return pearson(ranks(xs), ranks(ys))


def perm_p(xs, ys, observed, nperm=NPERM, seed=7):
    rng = random.Random(seed)
    ys = list(ys)
    hits = 0
    for _ in range(nperm):
        rng.shuffle(ys)
        if abs(spearman(xs, ys)) >= abs(observed):
            hits += 1
    return (hits + 1) / (nperm + 1)


def main():
    for p in ("depmap/Model.csv", "depmap/uxs1_gene_effect.csv",
              "depmap/expr_subset.csv"):
        if not os.path.exists(p):
            sys.exit(f"missing {p}")

    models = {r["ModelID"]: r for r in read_csv("depmap/Model.csv")}
    dep = {r["ModelID"]: float(r[GENE])
           for r in read_csv("depmap/uxs1_gene_effect.csv") if r[GENE]}
    expr = {}
    for r in read_csv("depmap/expr_subset.csv"):
        try:
            expr[r["ModelID"]] = {k: float(v) for k, v in r.items()
                                  if k != "ModelID" and v}
        except ValueError:
            continue

    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    say(f"DepMap 24Q4. {GENE} dependency (Chronos) versus expression "
        f"(log2 TPM+1)")
    say()

    for label, subset in (
        ("LUAD lines", {k for k, v in models.items()
                        if v.get("OncotreeCode", "").strip() == CODE}),
        ("all lines", set(models)),
    ):
        ids = [i for i in dep if i in expr and (label == "all lines" or i in subset)]
        if len(ids) < 10:
            say(f"{label}: only {len(ids)} usable lines, skipped")
            say()
            continue
        d = [dep[i] for i in ids]
        say(f"{label}: n = {len(ids)}")
        say(f"  {GENE} dependency: mean {statistics.mean(d):+.3f}")
        for g in ("UGDH", "UXS1", "UGP2"):
            if g not in expr[ids[0]]:
                continue
            e = [expr[i][g] for i in ids]
            r = spearman(e, d)
            p = perm_p(e, d, r)
            say(f"  {g} expression vs {GENE} dependency: rho {r:+.3f}  "
                f"p {p:.4f}")
        # tertile split on UGDH
        if "UGDH" in expr[ids[0]]:
            pairs = sorted(((expr[i]["UGDH"], dep[i]) for i in ids))
            k = len(pairs) // 3
            low = [v for _, v in pairs[:k]]
            high = [v for _, v in pairs[-k:]]
            say(f"  UGDH tertiles: low mean {statistics.mean(low):+.3f}, "
                f"high mean {statistics.mean(high):+.3f}, "
                f"difference {statistics.mean(high)-statistics.mean(low):+.3f}")
        say()

    say("Reading:")
    say("  A negative rho means high UGDH expression goes with a more negative")
    say(f"  {GENE} score, i.e. more dependent, which is the paper's prediction.")
    say("  Expression is not flux and DepMap is not the paper's p-UGDH(S476)")
    say("  measurement, so a null here weakens the generalisation, not the")
    say("  specific experiments.")

    with open(OUT, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
