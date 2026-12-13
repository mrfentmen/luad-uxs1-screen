"""Box-size robustness: redo the candidate screen and all calibrations at 18 A.

Pass 3 showed the true-ligand score moves 0.89 kcal/mol between a 15 A and an
18 A box, which is the same size as the shortlist margins. Pass 2 was internally
consistent (everything at 15 A), but that consistency was never tested.

This reruns the 300 candidates and all three calibrations at 18 A, rebuilds the
shortlist with the same pre-fixed criterion (beat the true ligand in at least two
pockets), and reports how much the two shortlists overlap. If the ranking is real
the overlap should be large; if the margins were box artefacts it will not be.
"""
import csv, os, re, statistics, subprocess, time
from multiprocessing import Pool

VINA = "./vina"
SIZE = "18"
POCKETS = {
    "nad2b69": ("rec.pdbqt", "41.79", "34.96", "24.85"),
    "nad4gll": ("rec4gll.pdbqt", "48.99", "25.34", "40.83"),
    "udp2b69": ("rec.pdbqt", "50.48", "21.14", "23.36"),
}
OUT = "box18_out"


def parse_best(path):
    best = None
    if not os.path.exists(path):
        return None
    for line in open(path, errors="ignore"):
        m = re.match(r"REMARK VINA RESULT:\s+(-?\d+\.\d+)", line)
        if m:
            v = float(m.group(1))
            if best is None or v < best:
                best = v
    return best


def dock(args):
    lig_path, tag, pocket = args
    rec, cx, cy, cz = POCKETS[pocket]
    out = f"{OUT}/{tag}_{pocket}.pdbqt"
    got = parse_best(out)
    if got is not None:
        return (tag, pocket, got)
    cmd = ([VINA, "--receptor", rec, "--ligand", lig_path,
            "--center_x", cx, "--center_y", cy, "--center_z", cz,
            "--size_x", SIZE, "--size_y", SIZE, "--size_z", SIZE,
            "--exhaustiveness", "8", "--num_modes", "1", "--seed", "42",
            "--cpu", "1", "--max_evals", "50000", "--out", out])
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=900)
    except subprocess.TimeoutExpired:
        return (tag, pocket, None)
    return (tag, pocket, parse_best(out))


def main():
    os.makedirs(OUT, exist_ok=True)
    cands = list(csv.DictReader(open("rescore.csv")))
    print(f"candidates: {len(cands)}", flush=True)

    jobs = []
    for c in cands:
        for pocket in POCKETS:
            jobs.append((f"lig3/{c['chembl_id']}.pdbqt", c["chembl_id"], pocket))
    # calibrations, same box
    jobs += [("nad.pdbqt", "REF_nad", "nad2b69"),
             ("nad.pdbqt", "REF_nad", "nad4gll"),
             ("udp.pdbqt", "REF_udp", "udp2b69")]
    print(f"runs: {len(jobs)}", flush=True)

    t0 = time.time()
    scores = {}
    with Pool(4) as pool:
        for i, (tag, pocket, val) in enumerate(pool.imap_unordered(job := dock, jobs, chunksize=2), 1):
            scores.setdefault(tag, {})[pocket] = val
            if i % 100 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(jobs)}  {el:.0f}s, {el/i*(len(jobs)-i):.0f}s left", flush=True)

    calib = {p: scores.get("REF_" + ("nad" if "nad" in p else "udp"), {}).get(p)
             for p in POCKETS}
    print("\ncalibrations at 18 A:")
    for p, v in calib.items():
        print(f"  {p:8s} {v}")

    with open("box18_scores.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chembl_id", "name", "group", "nad2b69_18", "nad4gll_18", "udp2b69_18"])
        for c in cands:
            s = scores.get(c["chembl_id"], {})
            w.writerow([c["chembl_id"], c["name"], c["group"]] +
                       ["" if s.get(p) is None else f"{s[p]:.3f}" for p in POCKETS])
    print(f"\nwrote box18_scores.csv  ({time.time()-t0:.0f}s)")

    # rebuild the shortlist with the identical criterion
    def f(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None

    rows = []
    for c in cands:
        s = scores.get(c["chembl_id"], {})
        vals = {p: s.get(p) for p in POCKETS}
        cleared = sum(1 for p, v in vals.items()
                      if v is not None and calib[p] is not None and v < calib[p])
        margin = sum(calib[p] - v for p, v in vals.items()
                     if v is not None and calib[p] is not None)
        rows.append(dict(cid=c["chembl_id"], name=c["name"], group=c["group"],
                         cleared=cleared, margin=margin))

    new = [r for r in rows if r["cleared"] >= 2]
    old = [r for r in csv.DictReader(open("final_shortlist.csv"))]
    old_ids = {r["chembl_id"] for r in old}
    new_ids = {r["cid"] for r in new}
    print(f"\nshortlist at 15 A: {len(old_ids)}")
    print(f"shortlist at 18 A: {len(new_ids)}")
    print(f"overlap: {len(old_ids & new_ids)}")
    print(f"  15 A only: {sorted(old_ids - new_ids)}")
    print(f"  18 A only: {sorted(new_ids - old_ids)}")

    print("\ntop 15 at 18 A")
    for r in sorted(new, key=lambda r: -r["margin"])[:15]:
        tag = "kept" if r["cid"] in old_ids else "NEW "
        print(f"  {tag} cleared {r['cleared']}/3 margin {r['margin']:+6.2f}  "
              f"{r['name'][:32]:32s} {r['cid']}")


if __name__ == "__main__":
    main()
