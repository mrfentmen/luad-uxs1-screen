"""Ensemble check: dock the top candidates into a second wild-type conformation.

2B69 is one crystal form at 1.21 A; 4gll is the same wild-type protein at 2.50 A
with NAD bound in a slightly different conformation. A molecule that scores well
in both is less likely to be an artefact of a single rigid pocket.

Its receptor was validated by redocking NAD: -9.743 kcal/mol, pose in the crystal
site. Resumable.
"""
import csv, os, re, statistics, subprocess, time
from multiprocessing import Pool

VINA = "./vina"
REC = "rec4gll.pdbqt"
BOX = ["--center_x", "48.99", "--center_y", "25.34", "--center_z", "40.83",
       "--size_x", "15", "--size_y", "15", "--size_z", "15"]
OUT = "gll_out"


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
    cands = [c for c in csv.DictReader(open("rescore.csv")) if c["group"] == "top"]
    print(f"ensemble candidates: {len(cands)}", flush=True)

    t0 = time.time()
    scores = {}
    with Pool(4) as pool:
        for i, (cid, val) in enumerate(
                pool.imap_unordered(job, [c["chembl_id"] for c in cands], chunksize=2), 1):
            scores[cid] = val
            if i % 50 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(cands)}  {el:.0f}s, {el/i*(len(cands)-i):.0f}s left",
                      flush=True)

    with open("gll_scores.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chembl_id", "name", "vina_4gll"])
        for c in cands:
            v = scores.get(c["chembl_id"])
            w.writerow([c["chembl_id"], c["name"], "" if v is None else f"{v:.3f}"])
    got = [v for v in scores.values() if v is not None]
    print(f"\nwrote gll_scores.csv: {len(got)}/{len(cands)} docked in {time.time()-t0:.0f}s")
    if got:
        print(f"median {statistics.median(got):.2f}  best {min(got):.2f}")


if __name__ == "__main__":
    main()
