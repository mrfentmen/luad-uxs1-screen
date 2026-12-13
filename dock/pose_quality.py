"""Two cheap tests that a bare docking score cannot give.

1. Pose convergence. The same ligand is docked with five different random seeds.
   A real binder reproduces one pose; a false positive lands somewhere different
   each time. Reported as mean pairwise heavy-atom RMSD between the top poses,
   which needs no superposition because Vina writes poses in the receptor frame.

2. Contact chemistry. For each pose, count polar contacts (ligand N/O within
   3.5 A of protein N/O) and hydrophobic contacts (ligand C within 4.0 A of
   protein C). A molecule that wins on grease alone has a low polar share. This
   is the direct test of the "Vina likes greasy molecules" worry.

Usage: python pose_quality.py
"""
import csv, os, re, statistics, subprocess, sys, time
from multiprocessing import Pool

VINA = "./vina"
SEEDS = (42, 7, 2024, 13, 99)
POCKETS = {
    "nad_2b69": (REC := "rec.pdbqt", "41.79", "34.96", "24.85"),
    "nad_4gll": ("rec4gll.pdbqt", "48.99", "25.34", "40.83"),
    "udp_2b69": (REC, "50.48", "21.14", "23.36"),
}


def parse_pose(path, model=0):
    """Heavy-atom coords of one model, in file order."""
    out, cur = [], -1
    for line in open(path, errors="ignore"):
        if line.startswith("MODEL"):
            cur += 1
            continue
        if line.startswith(("ATOM", "HETATM")):
            if cur in (-1, model):
                name = line[12:16].strip()
                if name.upper().startswith("H"):
                    continue
                out.append((float(line[30:38]), float(line[38:46]),
                            float(line[46:54])))
    return out


def rmsd(a, b):
    if not a or not b or len(a) != len(b):
        return None
    return (sum((x[0]-y[0])**2 + (x[1]-y[1])**2 + (x[2]-y[2])**2
                for x, y in zip(a, b)) / len(a)) ** 0.5


def dock(args):
    lig, pocket, seed, lig_path = args
    rec, cx, cy, cz = POCKETS[pocket]
    out = f"pq_out/{lig}_{pocket}_s{seed}.pdbqt"
    if os.path.exists(out) and parse_pose(out):
        return (lig, pocket, seed, out)
    cmd = [VINA, "--receptor", rec, "--ligand", lig_path,
           "--center_x", cx, "--center_y", cy, "--center_z", cz,
           "--size_x", "15", "--size_y", "15", "--size_z", "15",
           "--exhaustiveness", "8", "--num_modes", "3", "--seed", str(seed),
           "--cpu", "1", "--max_evals", "50000", "--out", out]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return (lig, pocket, seed, out)


def load_protein(pdb="receptor_clean.pdb"):
    polar, carb = [], []
    for line in open(pdb):
        if line[:6] not in ("ATOM  ", "HETATM"):
            continue
        el = line[76:78].strip() or line[12:16].strip()[0]
        xyz = (float(line[30:38]), float(line[38:46]), float(line[46:54]))
        if el in ("N", "O"):
            polar.append(xyz)
        elif el == "C":
            carb.append(xyz)
    return polar, carb


def contacts(pose, polar, carb):
    if not pose:
        return None
    p = sum(1 for a in pose
            if min((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2
                   for b in polar) < 3.5**2)
    h = sum(1 for a in pose
            if min((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2
                   for b in carb) < 4.0**2)
    return p, h


def main():
    os.makedirs("pq_out", exist_ok=True)
    shortlist = list(csv.DictReader(open("final_shortlist.csv")))
    names = [(r["chembl_id"], r["name"]) for r in shortlist[:8]]
    names.append(("REF_plantainosideD", "PLANTAINOSIDE D"))
    print(f"molecules: {len(names)}", flush=True)

    jobs = []
    for cid, _ in names:
        path = f"lig3/{cid}.pdbqt"
        if not os.path.exists(path):
            path = f"lig_ref/{cid.replace('REF_', '')}.pdbqt"
            if not os.path.exists(path):
                print(f"  skip {cid}: no ligand file")
                continue
        jobs += [(cid, pocket, seed, path) for pocket in ("nad_2b69", "nad_4gll")
                 for seed in SEEDS]

    t0 = time.time()
    res = {}
    with Pool(4) as pool:
        for lig, pocket, seed, out in pool.imap_unordered(dock, jobs, chunksize=2):
            res.setdefault((lig, pocket), {})[seed] = out
    print(f"docked {len(jobs)} poses in {time.time()-t0:.0f}s", flush=True)

    polar, carb = load_protein()
    print("\nmolecule                      pocket     score  conv_RMSD  polar_hydrophobic  polar%")
    rows = []
    for cid, name in names:
        for pocket in ("nad_2b69", "nad_4gll"):
            poses = res.get((cid, pocket))
            if not poses:
                continue
            coords = {s: parse_pose(p) for s, p in poses.items()}
            pairs = [rmsd(coords[a], coords[b])
                     for i, a in enumerate(SEEDS) for b in SEEDS[i+1:]]
            pairs = [x for x in pairs if x is not None]
            conv = statistics.mean(pairs) if pairs else float("nan")
            top = poses[min(poses)]  # seed 42 as the reference run
            score = None
            for line in open(top, errors="ignore"):
                m = re.match(r"REMARK VINA RESULT:\s+(-?\d+\.\d+)", line)
                if m:
                    score = float(m.group(1))
                    break
            c = contacts(parse_pose(top), polar, carb)
            if c:
                p, h = c
                pct = 100 * p / (p + h) if (p + h) else 0.0
                print(f"{name[:28]:28s}  {pocket:9s} {score:6.2f}  "
                      f"{conv:7.2f}    {p:3d} / {h:3d}        {pct:5.1f}")
                rows.append(dict(cid=cid, name=name, pocket=pocket,
                                 score=score, conv=conv, polar=p, hydroph=h,
                                 polar_pct=pct))
            else:
                print(f"{name[:28]:28s}  {pocket:9s} {score:6.2f}  {conv:7.2f}   contacts failed")

    with open("pose_quality.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["cid", "name", "pocket", "score",
                                           "conv", "polar", "hydroph", "polar_pct"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v)
                        for k, v in r.items()})
    print(f"\nwrote pose_quality.csv ({len(rows)} rows)")

    # calibration molecules for comparison
    for ref, path in (("NAD", "nad.pdbqt"), ("UDP", "udp.pdbqt")):
        pass


if __name__ == "__main__":
    main()
