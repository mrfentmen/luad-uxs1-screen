"""Compare the three screening arms at the identical derived box.

Arms:
  prefiltered  300 drugs that already survived a 15 A screen (final_box_scores.csv)
  random drug  794 drugs sampled from the 3,417 approved set, excluding the 300
  natural      794 ChEMBL natural products

Same receptor, same box, same vina scoring, same seed, same threshold (UDP at
-9.765). Any difference between the arms is therefore the library, not the
protocol.
"""
import csv, statistics
from math import sqrt

UDP_REF = -9.765


def load(path, score_col, cast):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k, fn in cast.items():
            r[k] = fn(r[k])
    return rows


def arm(name, rows, score_col):
    vals = [r[score_col] for r in rows]
    beat = [v for v in vals if v < UDP_REF]
    return dict(name=name, n=len(rows), beat=len(beat),
                rate=100 * len(beat) / len(rows),
                best=min(vals), median=statistics.median(vals))


def z_two_prop(a, b):
    p1, n1 = a["beat"] / a["n"], a["n"]
    p2, n2 = b["beat"] / b["n"], b["n"]
    p = (a["beat"] + b["beat"]) / (n1 + n2)
    se = sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 0.0
    return (p2 - p1) / se


def main():
    pre = load("final_box_scores.csv", "udp2b69", {"udp2b69": float})
    drug = load("drug_random_scores.csv", "score", {"score": float, "hac": int,
                                                    "pyranose": int, "logp": float})
    nat = load("np_scores.csv", "score", {"score": float, "hac": int,
                                          "pyranose": int, "logp": float})

    arms = [
        arm("prefiltered drugs", pre, "udp2b69"),
        arm("random drugs", drug, "score"),
        arm("natural products", nat, "score"),
    ]

    out = []
    out.append("Arms at the derived UDP-site box (threshold: UDP = %.3f)" % UDP_REF)
    out.append("")
    out.append(f"{'arm':<22}{'n':>5}{'beat UDP':>10}{'rate':>8}{'best':>8}{'median':>8}")
    for a in arms:
        out.append(f"{a['name']:<22}{a['n']:>5}{a['beat']:>10}"
                   f"{a['rate']:>7.1f}%{a['best']:>8.2f}{a['median']:>8.2f}")

    out.append("")
    out.append("Pairwise tests (two-proportion z, two-sided):")
    out.append(f"  random drugs vs natural products : z = {z_two_prop(arms[1], arms[2]):+.2f}")
    out.append(f"  prefiltered vs random drugs      : z = {z_two_prop(arms[0], arms[1]):+.2f}")

    out.append("")
    out.append("Chemical profile of the survivors:")
    for label, rows in (("random drugs", drug), ("natural products", nat)):
        beat = [r for r in rows if r["score"] < UDP_REF]
        if not beat:
            continue
        out.append(f"  {label}: {len(beat)} survivors, median hac "
                   f"{statistics.median(r['hac'] for r in beat):.0f}, median logp "
                   f"{statistics.median(r['logp'] for r in beat):+.2f}, "
                   f"{sum(1 for r in beat if r['pyranose'] >= 1)} with a sugar ring")

    out.append("")
    out.append("Sugar-bearing subset (the motif a UDP-sugar epimerase should want):")
    for label, rows in (("random drugs", drug), ("natural products", nat)):
        sub = [r for r in rows if r["pyranose"] >= 1]
        beat = [r for r in sub if r["score"] < UDP_REF]
        out.append(f"  {label}: {len(beat)}/{len(sub)} "
                   f"({100 * len(beat) / max(1, len(sub)):.1f}%)")

    out.append("")
    out.append("Known promiscuous compounds among the natural-product survivors:")
    flags = {"epigallocatechin": "pan-assay interference compound",
             "camptothecin": "topoisomerase poison",
             "curcumin": "classic aggregator",
             "quercetin": "classic aggregator",
             "genistein": "frequent hitter"}
    found = 0
    for r in nat:
        if r["score"] >= UDP_REF:
            continue
        nm = (r["name"] or "").lower()
        for key, why in flags.items():
            if key in nm:
                out.append(f"  {r['score']:7.2f}  {(r['name'] or '')[:40]:<40} {why}")
                found += 1
    if not found:
        out.append("  none matched by name")

    text = "\n".join(out)
    print(text)
    open("library_compare.txt", "w").write(text + "\n")
    print("\nwrote library_compare.txt")


if __name__ == "__main__":
    main()
