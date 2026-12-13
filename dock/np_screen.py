"""Screen natural products against the UXS1 UDP site at the derived box.

The pass-2 screen used approved drugs and produced survivors that were large,
greasy and short on polar contacts. Pass 5d explained why: the UDP sugar site
wants nucleotides, and 3 of 3,417 drugs resemble NAD at all. This repeats the
screen with 796 natural products, 130 of which carry a sugar-like ring.

Same receptor, same box, same seeds, same criterion as the derived-box run in
final_box.py, so the two libraries are directly comparable.
"""
import csv, os, re, statistics, subprocess, time
from multiprocessing import Pool

VINA = "./vina"
REC = "rec.pdbqt"
CENTRE = (50.48, 21.14, 23.36)
SIZE = (19.5, 16.2, 16.8)
# Defaults screen the natural-product set; the env overrides let the same code
# run the fair drug arm without a second copy of this file.
LIB = os.environ.get("SCREEN_LIB", "np_library.csv")
OUT = os.environ.get("SCREEN_OUT", "np_out")
LIG = os.environ.get("SCREEN_LIG", "lig_np")
SURFIX = os.environ.get("SCREEN_RESULT", "np_scores.csv")
NPROC = 3  # leave a core for the MM/GBSA run happening alongside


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
    cmd = [VINA, "--receptor", REC, "--ligand", f"{LIG}/{cid}.pdbqt",
           "--center_x", f"{CENTRE[0]}", "--center_y", f"{CENTRE[1]}",
           "--center_z", f"{CENTRE[2]}",
           "--size_x", f"{SIZE[0]}", "--size_y", f"{SIZE[1]}",
           "--size_z", f"{SIZE[2]}",
           "--exhaustiveness", "8", "--num_modes", "1", "--seed", "42",
           "--cpu", "1", "--max_evals", "50000", "--out", out]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=900)
    except subprocess.TimeoutExpired:
        return (cid, None)
    return (cid, parse_best(out))


def main():
    os.makedirs(OUT, exist_ok=True)
    lib = list(csv.DictReader(open(LIB)))
    print(f"library: {len(lib)} natural products")

    from smiles_to_pdbqt import prep
    prepared = 0
    for row in lib:
        path = f"{LIG}/{row['chembl_id']}.pdbqt"
        if os.path.exists(path):
            continue
        try:
            prep(row["smiles"], row["chembl_id"], LIG)
            prepared += 1
        except (SystemExit, Exception) as exc:
            print(f"  skip {row['chembl_id']}: {exc}")
        if prepared % 50 == 0 and prepared:
            print(f"  prepared {prepared}", flush=True)
    have = [r for r in lib if os.path.exists(f"{LIG}/{r['chembl_id']}.pdbqt")]
    print(f"prepared {len(have)}/{len(lib)} ligands")

    udp_ref = parse_best("final_out/REF_udp2b69.pdbqt")
    if udp_ref is None:
        raise SystemExit("no UDP reference pose; run the derived-box screen first")
    print(f"UDP reference at this box: {udp_ref:.3f}")

    t0 = time.time()
    scores = {}
    with Pool(NPROC) as pool:
        for i, (cid, val) in enumerate(
                pool.imap_unordered(job, [r["chembl_id"] for r in have], chunksize=2), 1):
            scores[cid] = val
            if i % 100 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(have)}  {el:.0f}s, {el / i * (len(have) - i):.0f}s left",
                      flush=True)

    rows = []
    for r in have:
        s = scores.get(r["chembl_id"])
        if s is None:
            continue
        rows.append(dict(r, score=s, clears=s < udp_ref))

    rows.sort(key=lambda r: r["score"])
    with open(SURFIX, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["chembl_id", "name", "smiles", "hac",
                                           "hbd", "hba", "rot", "logp", "rings",
                                           "pyranose", "score", "clears"])
        w.writeheader()
        for r in rows:
            w.writerow(r)

    vals = [r["score"] for r in rows]
    beat = [r for r in rows if r["clears"]]
    sugar = [r for r in rows if int(r["pyranose"]) >= 1]
    sugar_beat = [r for r in sugar if r["clears"]]
    print(f"\nscored {len(rows)}; median {statistics.median(vals):.2f}, "
          f"best {min(vals):.2f}")
    print(f"beat UDP ({udp_ref:.2f}): {len(beat)} ({100*len(beat)/len(rows):.1f}%)")
    print(f"sugar-bearing: {len(sugar)}, of which beat UDP: {len(sugar_beat)} "
          f"({100*len(sugar_beat)/max(1,len(sugar)):.1f}%)")
    print("\ntop 15")
    for r in rows[:15]:
        tag = "sugar" if int(r["pyranose"]) >= 1 else "     "
        print(f"  {r['score']:7.2f}  {tag}  hac {r['hac']:>2}  logp {r['logp']:>5}  "
              f"{(r['name'] or r['chembl_id'])[:34]}")
    print(f"\nwrote {SURFIX} ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
