"""The final run: boxes derived from the crystal ligand, nothing chosen by hand.

The previous passes used 15 A and 18 A boxes, and the answer changed between them.
Both numbers were arbitrary. This derives each box from the crystal ligand it is
meant to contain:

    centre = centroid of the crystal ligand
    size   = per-axis ligand span + 2 * PAD, floor 16 A

PAD = 5 A, which is the usual allowance for a ligand to extend past the crystallo-
graphic pose. The same derivation is applied to the calibration and to the
candidates, so the comparison is at least internally consistent by construction.

One run, one setting, and whatever it says is the answer.
"""
import csv, math, os, re, statistics, subprocess, time
from multiprocessing import Pool

VINA = "./vina"
PAD = 5.0
FLOOR = 16.0
OUT = "final_out"

POCKETS = {
    "nad2b69": dict(pdb="2B69.pdb", chain="A", het="NAD", resseq=None,
                    rec="rec.pdbqt", ref="nad.pdbqt"),
    "nad4gll": dict(pdb="4gll.pdb", chain="A", het="NAD", resseq=None,
                    rec="rec4gll.pdbqt", ref="nad.pdbqt"),
    "udp2b69": dict(pdb="2B69.pdb", chain="A", het="UDP", resseq="900",
                    rec="rec.pdbqt", ref="udp.pdbqt"),
}


def crystal_envelope(pdb, chain, het, resseq):
    pts = []
    for line in open(pdb):
        if line[:6] != "HETATM":
            continue
        if line[17:20].strip() != het or line[21] != chain:
            continue
        if resseq and line[22:27].strip() != resseq:
            continue
        pts.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
    if not pts:
        raise SystemExit(f"no {het} in {pdb} chain {chain}")
    centre = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    span = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    box = [max(FLOOR, s + 2 * PAD) for s in span]
    return centre, span, box, len(pts)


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


def job(args):
    lig_path, tag, pocket, geom = args
    cx, cy, cz, bx, by, bz = geom
    rec = POCKETS[pocket]["rec"]
    out = f"{OUT}/{tag}_{pocket}.pdbqt"
    got = parse_best(out)
    if got is not None:
        return (tag, pocket, got)
    cmd = [VINA, "--receptor", rec, "--ligand", lig_path,
           "--center_x", f"{cx:.2f}", "--center_y", f"{cy:.2f}",
           "--center_z", f"{cz:.2f}",
           "--size_x", f"{bx:.2f}", "--size_y", f"{by:.2f}",
           "--size_z", f"{bz:.2f}",
           "--exhaustiveness", "8", "--num_modes", "1", "--seed", "42",
           "--cpu", "1", "--max_evals", "50000", "--out", out]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=900)
    except subprocess.TimeoutExpired:
        return (tag, pocket, None)
    return (tag, pocket, parse_best(out))


def main():
    os.makedirs(OUT, exist_ok=True)
    geom = {}
    print("boxes derived from the crystal ligand (pad %.1f A):" % PAD)
    for name, spec in POCKETS.items():
        c, span, box, n = crystal_envelope(spec["pdb"], spec["chain"],
                                           spec["het"], spec["resseq"])
        geom[name] = (*c, *box)
        print(f"  {name:8s} {n} atoms | centre {c[0]:.2f} {c[1]:.2f} {c[2]:.2f}"
              f" | span {span[0]:.1f} {span[1]:.1f} {span[2]:.1f}"
              f" | box {box[0]:.1f} {box[1]:.1f} {box[2]:.1f}")

    cands = list(csv.DictReader(open("rescore.csv")))
    jobs = []
    for c in cands:
        for p in POCKETS:
            jobs.append((f"lig3/{c['chembl_id']}.pdbqt", c["chembl_id"], p, geom[p]))
    for p, spec in POCKETS.items():
        jobs.append((spec["ref"], "REF", p, geom[p]))
    print(f"\nruns: {len(jobs)}", flush=True)

    t0 = time.time()
    scores = {}
    with Pool(4) as pool:
        for i, (tag, pocket, val) in enumerate(pool.imap_unordered(job, jobs, chunksize=2), 1):
            scores.setdefault(tag, {})[pocket] = val
            if i % 150 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(jobs)}  {el:.0f}s, {el/ i * (len(jobs)-i):.0f}s left", flush=True)

    calib = scores["REF"]
    print("\ncalibrations at the derived box:")
    for p, v in calib.items():
        print(f"  {p:8s} {v}")

    with open("final_box_scores.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chembl_id", "name", "group", "nad2b69", "nad4gll", "udp2b69",
                    "cleared", "margin"])
        rows = []
        for c in cands:
            s = scores.get(c["chembl_id"], {})
            cleared = sum(1 for p in POCKETS
                          if s.get(p) is not None and s[p] < calib[p])
            margin = sum(calib[p] - s[p] for p in POCKETS if s.get(p) is not None)
            rows.append(dict(cid=c["chembl_id"], name=c["name"], group=c["group"],
                             cleared=cleared, margin=margin,
                             **{p: s.get(p) for p in POCKETS}))
        for r in sorted(rows, key=lambda r: (-r["cleared"], -r["margin"])):
            w.writerow([r["cid"], r["name"], r["group"],
                        *["" if r[p] is None else f"{r[p]:.3f}" for p in POCKETS],
                        r["cleared"], f"{r['margin']:.3f}"])

    keep = [r for r in rows if r["cleared"] >= 2]
    old18 = {r["chembl_id"] for r in csv.DictReader(open("final_shortlist.csv"))}
    print(f"\nshortlist at the derived box: {len(keep)}")
    print(f"  from the 15 A shortlist: {len({r['cid'] for r in keep} & old18)}")
    print("\n  cleared 3/3:")
    for r in [x for x in keep if x["cleared"] == 3]:
        print(f"    margin {r['margin']:+6.2f}  {r['name'][:34]:34s} {r['cid']}")
    print("  cleared 2/3:")
    for r in [x for x in keep if x["cleared"] == 2]:
        print(f"    margin {r['margin']:+6.2f}  {r['name'][:34]:34s} {r['cid']}")
    print(f"\nwrote final_box_scores.csv ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
