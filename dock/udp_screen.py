"""Second-pocket screen: dock the candidate set into the UDP substrate site.

The UDP site was validated by redocking the crystal UDP (centroid 0.70 A, 97% of
atoms within 2 A of the crystal pose). This script puts the same 400 candidates
from rescore.py into that pocket so a molecule can be judged on two independent
sites instead of one.

Resumable: finished poses are read back instead of redocked.
"""
import csv, os, re, subprocess, time
from multiprocessing import Pool

VINA = "./vina"
REC = "rec.pdbqt"
BOX = ["--center_x", "50.48", "--center_y", "21.14", "--center_z", "23.36",
       "--size_x", "15", "--size_y", "15", "--size_z", "15"]
OUT = "udp_out"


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


def job(cid):
    out = f"{OUT}/{cid}.pdbqt"
    got = parse_best(out)
    if got is not None:
        return (cid, got)
    cmd = ([VINA, "--receptor", REC, "--ligand", f"lig3/{cid}.pdbqt"] + BOX +
           ["--exhaustiveness", "8", "--num_modes", "5", "--seed", "42",
            "--cpu", "1", "--max_evals", "50000", "--out", out])
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=600)
    except subprocess.TimeoutExpired:
        return (cid, None)
    return (cid, parse_best(out))


def main():
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists("rescore.csv"):
        raise SystemExit("rescore.csv missing - run rescore.py first")
    cands = list(csv.DictReader(open("rescore.csv")))
    cids = [c["chembl_id"] for c in cands]
    print(f"candidates: {len(cids)}", flush=True)

    t0 = time.time()
    scores = {}
    with Pool(4) as pool:
        for i, (cid, val) in enumerate(pool.imap_unordered(job, cids, chunksize=2), 1):
            scores[cid] = val
            if i % 100 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(cids)}  {el:.0f}s elapsed, "
                      f"{el/i*(len(cids)-i):.0f}s left", flush=True)

    with open("udp_site_scores.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chembl_id", "name", "group", "udp_site_vina"])
        for c in cands:
            v = scores.get(c["chembl_id"])
            w.writerow([c["chembl_id"], c["name"], c["group"],
                        "" if v is None else f"{v:.3f}"])
    got = [v for v in scores.values() if v is not None]
    print(f"\nwrote udp_site_scores.csv: {len(got)}/{len(cids)} docked, "
          f"{time.time()-t0:.0f}s total")
    if got:
        import statistics
        print(f"median {statistics.median(got):.2f}  best {min(got):.2f}")


if __name__ == "__main__":
    main()
