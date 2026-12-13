"""Pass 8b: is UXS1 actually a dependency in LUAD?

The project picked UXS1 because it is reported to be required in LUAD models.
That claim came from one paper and was never checked against anything. DepMap
measures it directly: a Chronos score of -1 means "as essential as the median
common-essential gene", 0 means "knocking it out does nothing".

Two things make this a real audit rather than a quote:

  - the same LUAD lines provide a null distribution over ~18,000 genes, so
    UXS1 gets a rank instead of a bare number
  - the common-essential and nonessential control sets are scored the same way,
    so "is -0.x a lot?" is answered by measurement instead of by memory

Reads only files written by depmap_strip.py. No network.
"""
import csv, os, statistics, sys

GENE = os.environ.get("GENE", "UXS1")
CODE = "LUAD"
OUT = os.environ.get("AUDIT_OUT", "depmap_audit.txt")


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def gene_symbol(cell):
    return cell.split(" ")[0].strip()


def main():
    for p in ("depmap/Model.csv", "depmap/uxs1_gene_effect.csv",
              "depmap/luad_gene_means.csv"):
        if not os.path.exists(p):
            sys.exit(f"missing {p}; run depmap_fetch.sh")

    models = {r["ModelID"]: r for r in read_csv("depmap/Model.csv")}
    luad = {k for k, v in models.items()
            if v.get("OncotreeCode", "").strip() == CODE}
    scores = {r["ModelID"]: float(r[GENE])
              for r in read_csv("depmap/uxs1_gene_effect.csv")
              if r[GENE]}
    means = {r["gene"]: float(r["mean_luad"])
             for r in read_csv("depmap/luad_gene_means.csv")}

    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    say(f"DepMap 24Q4 CRISPR (Chronos). Disease filter: OncotreeCode {CODE}")
    say(f"gene of interest: {GENE}")
    say()

    luad_scores = {k: v for k, v in scores.items() if k in luad}
    all_scores = list(scores.values())
    say(f"cell lines with a {GENE} score: {len(all_scores)}")
    say(f"of those, LUAD: {len(luad_scores)}")
    say()

    if not luad_scores:
        sys.exit("no LUAD lines scored")

    vals = sorted(luad_scores.values())
    mean = statistics.mean(vals)
    med = statistics.median(vals)
    say(f"{GENE} in LUAD lines")
    say(f"  mean   {mean:+.3f}")
    say(f"  median {med:+.3f}")
    say(f"  min    {min(vals):+.3f}  ({models[min(luad_scores, key=luad_scores.get)]['CellLineName']})")
    say(f"  max    {max(vals):+.3f}")
    say(f"  dependent (<= -0.5): {sum(1 for v in vals if v <= -0.5)}/{len(vals)}")
    say(f"  strongly dependent (<= -1.0): {sum(1 for v in vals if v <= -1.0)}/{len(vals)}")
    say()

    other = [v for k, v in scores.items() if k not in luad]
    say(f"{GENE} across all lineages, for comparison")
    say(f"  all      mean {statistics.mean(all_scores):+.3f}   "
        f"median {statistics.median(all_scores):+.3f}   n {len(all_scores)}")
    say(f"  non-LUAD mean {statistics.mean(other):+.3f}   "
        f"median {statistics.median(other):+.3f}   n {len(other)}")
    say(f"  LUAD minus non-LUAD: {mean - statistics.mean(other):+.3f}")
    say()

    say("named LUAD lines (DepMap spells them with hyphens)")
    for cell in ("A549", "PC-9", "HCC-827", "NCI-H1975", "NCI-H2126",
                 "NCI-H358", "Calu-6", "Calu-3", "HCC4006", "HCC2935"):
        hit = [(k, v) for k, v in scores.items()
               if models.get(k, {}).get("CellLineName", "").lower() == cell.lower()]
        if hit:
            k, v = hit[0]
            tag = ("LUAD" if k in luad
                   else models[k].get("OncotreePrimaryDisease", "?") or "?")
            say(f"  {cell:10s} {v:+.3f}   ({tag})")
    say()

    # rank among every gene measured in the same LUAD lines
    ranked = sorted(means.items(), key=lambda kv: kv[1])
    if GENE in means:
        pos = [g for g, _ in ranked].index(GENE)
        pct = 100.0 * pos / len(ranked)
        say(f"rank of {GENE} among {len(ranked)} genes by mean LUAD dependency")
        say(f"  position {pos + 1} of {len(ranked)} (1 = most essential); "
            f"{pct:.1f}% of genes are more essential, "
            f"so UXS1 is more essential than {100.0 - pct:.1f}%")
        say(f"  bottom decile starts at {ranked[len(ranked)//10][1]:+.3f}")
    else:
        say(f"{GENE} absent from the LUAD gene means; cannot rank")
    say()

    for name, path in (("common-essential", "depmap/common_essential.csv"),
                       ("nonessential", "depmap/nonessential.csv")):
        if not os.path.exists(path):
            continue
        genes = [gene_symbol(r["Gene"]) for r in read_csv(path)]
        present = [means[g] for g in genes if g in means]
        if not present:
            continue
        present.sort()
        say(f"{name} control set in these LUAD lines (n={len(present)})")
        say(f"  mean {statistics.mean(present):+.3f}   median {statistics.median(present):+.3f}"
            f"   range {present[0]:+.3f} to {present[-1]:+.3f}")
        if GENE in means:
            inside = sum(1 for v in present if v < means[GENE])
            say(f"  {GENE} is more essential than {inside}/{len(present)} "
                f"({100.0*inside/len(present):.0f}%) of them")
        say()

    verdict = []
    if GENE in means:
        if means[GENE] <= -1.0:
            verdict.append(f"{GENE} behaves like a common-essential gene in LUAD")
        elif means[GENE] <= -0.5:
            verdict.append(f"{GENE} is a real but moderate dependency in LUAD")
        else:
            verdict.append(f"{GENE} is NOT a dependency in LUAD by the -0.5 threshold")
        d = sum(1 for v in vals if v <= -0.5) / len(vals)
        verdict.append(f"{100*d:.0f}% of LUAD lines cross the dependency threshold")
    say("VERDICT")
    for v in verdict:
        say(f"  {v}")

    with open(OUT, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
