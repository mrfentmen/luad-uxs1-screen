"""Diagnose why the first virtual screen produced an uninformative ranking.

Three questions, all answered by measurement:
  1. search noise  - how far does an exh=1 score drift at exh=8?  (vs the signal we seek)
  2. size bias     - how much of the score is explained by heavy-atom count alone?
  3. true ligand   - where does NAD (the real binder) sit in the library distribution?
"""
import csv, os, re, subprocess, statistics, sys, time
from multiprocessing import Pool

VINA = "./vina"
REC = "rec.pdbqt"
BOX = ["--center_x", "41.79", "--center_y", "34.96", "--center_z", "24.85",
       "--size_x", "15", "--size_y", "15", "--size_z", "15"]


def best_score(path):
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


def dock(sample_id, lig_path, exh, seed, max_evals=200000, out_dir="diag"):
    os.makedirs(out_dir, exist_ok=True)
    out = f"{out_dir}/{sample_id}_e{exh}_s{seed}.pdbqt"
    if os.path.exists(out) and best_score(out) is not None:
        return best_score(out)
    cmd = ([VINA, "--receptor", REC, "--ligand", lig_path] + BOX +
           ["--exhaustiveness", str(exh), "--num_modes", "5",
            "--seed", str(seed), "--cpu", "1",
            "--max_evals", str(max_evals), "--out", out])
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return best_score(out)


def heavy_atoms(smiles):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None
    frags = Chem.GetMolFrags(m, asMols=True, sanitizeFrags=True)
    return max(frags, key=lambda x: x.GetNumHeavyAtoms()).GetNumHeavyAtoms()


def main():
    meta = {r["chembl_id"]: r for r in csv.DictReader(open("chembl_approved.csv"))}

    # ---------- load scores + sizes ----------
    rows = []
    for r in csv.DictReader(open("docking_scores.csv")):
        v = float(r["vina_kcal_per_mol"])
        if v > 0:
            continue
        smi = meta.get(r["chembl_id"], {}).get("smiles", "")
        n = heavy_atoms(smi) if smi else None
        if n is None:
            continue
        rows.append(dict(cid=r["chembl_id"], name=r["name"], score=v, heavy=n))
    rows.sort(key=lambda x: x["score"])
    print(f"[data] sane molecules with sizes: {len(rows)}")

    # ---------- 2. size bias ----------
    try:
        import numpy as np
        xs = np.array([r["heavy"] for r in rows], dtype=float)
        ys = np.array([r["score"] for r in rows], dtype=float)
        A = np.vstack([np.ones_like(xs), xs]).T
        coef, *_ = np.linalg.lstsq(A, ys, rcond=None)
        pred = A @ coef
        ss_res = float(((ys - pred) ** 2).sum())
        ss_tot = float(((ys - ys.mean()) ** 2).sum())
        r2 = 1 - ss_res / ss_tot
        resid = ys - pred
        print("\n=== 2. SIZE BIAS ===")
        print(f"linear fit  score = {coef[0]:.3f} + {coef[1]:.4f} * heavy_atoms")
        print(f"R^2 of heavy-atom count alone: {r2:.3f}")
        print(f"score std {ys.std():.2f} kcal/mol, residual std {resid.std():.2f}")
        # examine mid-size band, which is what we actually want to rank
        band = [r for r in rows if 20 <= r["heavy"] <= 35]
        print(f"molecules with 20-35 heavy atoms: {len(band)}"
              f"  median score {statistics.median([r['score'] for r in band]):.2f}")
        # residual ranking: remove the size term, then look at the top
        for r, e in zip(rows, resid):
            r["resid"] = float(e)
        by_resid = sorted(rows, key=lambda x: x["resid"])[:20]
        print("\nTOP 20 BY SIZE-CORRECTED SCORE (residual, negative = better than size predicts)")
        for r in by_resid:
            print(f"  resid {r['resid']:+6.2f}  raw {r['score']:7.2f}  "
                  f"{r['heavy']:3d}ha  {r['name'][:32]:32s} {r['cid']}")
        with open("diag_size_corrected.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["chembl_id", "name", "vina", "heavy_atoms", "residual"])
            for r in sorted(rows, key=lambda x: x["resid"]):
                w.writerow([r["cid"], r["name"], f"{r['score']:.2f}",
                            r["heavy"], f"{r['resid']:.4f}"])
    except ImportError:
        print("numpy missing, skipping size fit")
        resid = [0.0] * len(rows)

    # ---------- 3. true ligand percentile ----------
    print("\n=== 3. TRUE LIGAND (NAD) ===")
    nad = dock("nad", "nad.pdbqt", 8, 42, max_evals=200000)
    print(f"NAD re-docked at exhaustiveness 8: {nad} kcal/mol")
    better = sum(1 for r in rows if r["score"] < nad)
    print(f"NAD beats {better} of {len(rows)} drugs ({100*better/len(rows):.1f}%)")
    print(f"library median {statistics.median([r['score'] for r in rows]):.2f}, "
          f"best {rows[0]['score']:.2f}")

    # ---------- 1. search noise ----------
    print("\n=== 1. SEARCH NOISE (exh 1 vs exh 8) ===")
    step = max(1, len(rows) // 30)
    sample = rows[::step][:30]
    jobs = [(r["cid"], f"lig3/{r['cid']}.pdbqt", 8, 42) for r in sample]
    jobs += [(r["cid"], f"lig3/{r['cid']}.pdbqt", 8, 7) for r in sample]
    t0 = time.time()
    with Pool(4) as p:
        vals = p.starmap(dock, jobs)
    dt = time.time() - t0
    n = len(sample)
    r42 = vals[:n]
    r7 = vals[n:]
    diffs, seed_diffs, noisy = [], [], 0
    for r, a, b in zip(sample, r42, r7):
        if a is None or b is None:
            noisy += 1
            continue
        diffs.append(abs(a - r["score"]))
        seed_diffs.append(abs(a - b))
    if diffs:
        print(f"sample: {n} molecules, random across the whole ranking, {dt:.0f}s wall")
        print(f"mean |exh1 - exh8|          : {statistics.mean(diffs):.2f} kcal/mol")
        print(f"median |exh1 - exh8|        : {statistics.median(diffs):.2f}")
        print(f"max    |exh1 - exh8|        : {max(diffs):.2f}")
        print(f"mean |seed42 - seed7| (exh8): {statistics.mean(seed_diffs):.2f} kcal/mol")
        better = sum(1 for r, a in zip(sample, r42) if a is not None and a < r["score"])
        worse = sum(1 for r, a in zip(sample, r42) if a is not None and a > r["score"])
        print(f"exh8 found a BETTER (lower) score than exh1: {better}/{len(r42)}")
        print(f"exh8 found a WORSE  (higher) score than exh1: {worse}/{len(r42)}")
    print(f"failed/empty poses: {noisy}")

    # ---------- the signal we are trying to detect ----------
    print("\n=== SIGNAL SIZE ===")
    print("The enrichment test looked for a 0.11 kcal/mol difference.")
    if diffs:
        print(f"Search noise alone is {statistics.mean(diffs):.2f} kcal/mol.")
        print("VERDICT: " + ("search noise EXCEEDS the signal being tested"
                             if statistics.mean(diffs) > 0.11
                             else "search noise is below the signal"))


if __name__ == "__main__":
    main()
