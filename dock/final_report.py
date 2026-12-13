"""Combine the three pocket screens into one calibrated ranking.

Each pocket has a measured true-ligand score from redocking the crystal ligand:

    NAD site in 2B69  NAD  -10.031
    NAD site in 4gll  NAD   -9.743
    UDP site in 2B69  UDP   -9.775

A candidate "clears" a pocket when it scores better (more negative) than the
true ligand does in that same pocket. Clearing two or three pockets is the
shortlist criterion, fixed before looking at which molecules clear it.

Writes final_shortlist.csv and prints the tables used in the report.
"""
import csv, statistics
from itertools import combinations

CALIB = {"nad_2b69": -10.031, "nad_4gll": -9.743, "udp_2b69": -9.775}


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load():
    rows = {}
    for r in csv.DictReader(open("rescore.csv")):
        rows[r["chembl_id"]] = dict(
            cid=r["chembl_id"], name=r["name"], group=r["group"],
            vina=num(r["vina_best"]), vinardo=num(r["vinardo_best"]),
            heavy=num(r["heavy_atoms"]))
    for r in csv.DictReader(open("gll_scores.csv")):
        if r["chembl_id"] in rows:
            rows[r["chembl_id"]]["gll"] = num(r["vina_4gll"])
    for r in csv.DictReader(open("udp_site_scores.csv")):
        if r["chembl_id"] in rows:
            rows[r["chembl_id"]]["udp"] = num(r["udp_site_vina"])
    return [r for r in rows.values() if r["vina"] is not None]


def spearman(a, b):
    try:
        from scipy.stats import spearmanr
        rho, p = spearmanr(a, b)
        return rho, p
    except ImportError:
        return float("nan"), float("nan")


def main():
    rows = load()
    for r in rows:
        pockets = {"nad_2b69": r["vina"], "nad_4gll": r.get("gll"),
                   "udp_2b69": r.get("udp")}
        r["pockets"] = pockets
        r["cleared"] = sum(1 for k, v in pockets.items()
                           if v is not None and v < CALIB[k])
        r["margin"] = sum(CALIB[k] - v for k, v in pockets.items() if v is not None)
        r["nmargin"] = len([v for v in pockets.values() if v is not None])

    n = len(rows)
    print(f"molecules with a 2B69 NAD score: {n}")
    print(f"  also scored in 4gll: {sum(1 for r in rows if r.get('gll') is not None)}")
    print(f"  also scored at UDP:  {sum(1 for r in rows if r.get('udp') is not None)}")

    print("\n=== how the true ligand places in each pocket ===")
    for key, label, field in (("nad_2b69", "NAD in 2B69", "vina"),
                              ("nad_4gll", "NAD in 4gll", "gll"),
                              ("udp_2b69", "UDP in 2B69", "udp")):
        vals = [r[field] for r in rows if r.get(field) is not None]
        beat = sum(1 for v in vals if v < CALIB[key])
        print(f"  {label:14s} true ligand {CALIB[key]:7.3f} | "
              f"beat by {beat}/{len(vals)} ({100*beat/len(vals):.1f}%) | "
              f"median {statistics.median(vals):.2f}")

    print("\n=== do the pockets agree with each other? ===")
    pairs = [("vina", "gll", "2B69 NAD vs 4gll NAD"),
             ("vina", "udp", "2B69 NAD vs 2B69 UDP"),
             ("gll", "udp", "4gll NAD vs 2B69 UDP")]
    for a, b, label in pairs:
        sub = [r for r in rows if r.get(a) is not None and r.get(b) is not None]
        rho, p = spearman([r[a] for r in sub], [r[b] for r in sub])
        print(f"  {label:26s} rho={rho:+.3f} p={p:.2g} n={len(sub)}")

    print("\n=== shortlist: cleared at least two pockets ===")
    for need in (3, 2):
        sub = [r for r in rows if r["cleared"] >= need]
        print(f"  cleared {need} of 3: {len(sub)} molecules")
        if need == 3 and not sub:
            continue
        for r in sorted(sub, key=lambda r: -r["margin"])[:20]:
            p = r["pockets"]
            def fmt(v):
                return "  n/a " if v is None else f"{v:7.2f}"
            print(f"   margin {r['margin']:+6.2f} cleared {r['cleared']}/3  "
                  f"NAD2B69 {fmt(p['nad_2b69'])}  NAD4gll {fmt(p.get('nad_4gll'))}  "
                  f"UDP {fmt(p.get('udp_2b69'))}  {r['name'][:30]:30s} {r['cid']}")

    keep = [r for r in rows if r["cleared"] >= 2]
    keep.sort(key=lambda r: -r["margin"])
    with open("final_shortlist.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "chembl_id", "name", "cleared_pockets",
                    "margin_kcal", "vina_nad_2b69", "vina_nad_4gll",
                    "vina_udp_2b69", "vinardo_nad_2b69", "heavy_atoms"])
        for i, r in enumerate(keep, 1):
            p = r["pockets"]
            w.writerow([i, r["cid"], r["name"], r["cleared"],
                        f"{r['margin']:.3f}",
                        "" if p["nad_2b69"] is None else f"{p['nad_2b69']:.3f}",
                        "" if p.get("nad_4gll") is None else f"{p['nad_4gll']:.3f}",
                        "" if p.get("udp_2b69") is None else f"{p['udp_2b69']:.3f}",
                        "" if r["vinardo"] is None else f"{r['vinardo']:.3f}",
                        "" if r["heavy"] is None else int(r["heavy"])])
    print(f"\nwrote final_shortlist.csv with {len(keep)} molecules")

    # how many of the shortlist came from the random control group
    rnd = [r for r in keep if r["group"] == "random"]
    print(f"of those, {len(rnd)} came from the random control group "
          f"({[r['name'] for r in rnd]})")


if __name__ == "__main__":
    main()
