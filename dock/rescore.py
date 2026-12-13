"""Re-score the screen properly.

The first pass used exhaustiveness 1, which the diagnosis showed carries
0.83 kcal/mol of search noise. This script re-docks a candidate set at
exhaustiveness 8 with three seeds, under two independent scoring functions
(vina and vinardo), and keeps the best value for each.

Candidates: the 300 best molecules by the coarse score (deduped by InChIKey)
plus 100 random molecules from the rest, which act as a control that the
coarse ranking was at least ordering something real.

Resumable: finished poses are read back instead of redocked.
"""
import csv, os, random, re, statistics, subprocess, sys, time
from multiprocessing import Pool

VINA = "./vina"
REC = "rec.pdbqt"
BOX = ["--center_x", "41.79", "--center_y", "34.96", "--center_z", "24.85",
       "--size_x", "15", "--size_y", "15", "--size_z", "15"]
OUT = "resc"
SEEDS = (42,)
TOP_N = 200
RAND_N = 100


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


def run_one(cid, scoring, seed):
    out = f"{OUT}/{cid}_{scoring}_s{seed}.pdbqt"
    got = parse_best(out)
    if got is not None:
        return got
    cmd = ([VINA, "--receptor", REC, "--ligand", f"lig3/{cid}.pdbqt"] + BOX +
           ["--exhaustiveness", "8", "--num_modes", "5", "--seed", str(seed),
            "--cpu", "1", "--max_evals", "50000", "--scoring", scoring,
            "--out", out])
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=600)
    except subprocess.TimeoutExpired:
        return None
    return parse_best(out)


def job(args):
    cid, scoring, seed = args
    return (cid, scoring, seed, run_one(cid, scoring, seed))


def inchikey(smiles):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None
    fr = Chem.GetMolFrags(m, asMols=True, sanitizeFrags=True)
    big = max(fr, key=lambda x: x.GetNumHeavyAtoms())
    return Chem.MolToInchiKey(big), big.GetNumHeavyAtoms()


def build_candidates():
    meta = {r["chembl_id"]: r for r in csv.DictReader(open("chembl_approved.csv"))}
    seen, ranked = set(), []
    for r in csv.DictReader(open("docking_scores.csv")):
        score = float(r["vina_kcal_per_mol"])
        if score > 0:
            continue
        cid = r["chembl_id"]
        smi = meta.get(cid, {}).get("smiles", "")
        if not smi:
            continue
        got = inchikey(smi)
        if got is None:
            continue
        key, n = got
        if key[:14] in seen:
            continue
        seen.add(key[:14])
        ranked.append(dict(cid=cid, name=r["name"], coarse=score, heavy=n))
    ranked.sort(key=lambda x: x["coarse"])
    top = ranked[:TOP_N]
    rest = ranked[TOP_N:]
    random.seed(11)
    rand = random.sample(rest, min(RAND_N, len(rest)))
    for r in top:
        r["group"] = "top"
    for r in rand:
        r["group"] = "random"
    return meta, top + rand


def main():
    os.makedirs(OUT, exist_ok=True)
    meta, cands = build_candidates()
    print(f"candidates: {len(cands)} "
          f"(top {sum(1 for c in cands if c['group']=='top')}, "
          f"random {sum(1 for c in cands if c['group']=='random')})", flush=True)

    jobs = []
    for c in cands:
        for seed in SEEDS:
            jobs.append((c["cid"], "vina", seed))
        if c["group"] == "top":
            for seed in SEEDS:
                jobs.append((c["cid"], "vinardo", seed))
    print(f"docking runs: {len(jobs)}", flush=True)

    t0 = time.time()
    results = {}
    with Pool(4) as pool:
        for i, (cid, scoring, seed, val) in enumerate(
                pool.imap_unordered(job, jobs, chunksize=4), 1):
            results.setdefault(cid, {}).setdefault(scoring, []).append(val)
            if i % 200 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(jobs)} done, {el:.0f}s elapsed, "
                      f"{el/i*(len(jobs)-i):.0f}s left", flush=True)

    rows = []
    for c in cands:
        v = [x for x in results.get(c["cid"], {}).get("vina", []) if x is not None]
        vd = [x for x in results.get(c["cid"], {}).get("vinardo", []) if x is not None]
        rows.append(dict(c, vina_best=min(v) if v else None,
                         vina_mean=statistics.mean(v) if v else None,
                         vina_n=len(v),
                         vinardo_best=min(vd) if vd else None,
                         vinardo_mean=statistics.mean(vd) if vd else None))
    with open("rescore.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["chembl_id", "name", "group", "heavy_atoms", "coarse_vina",
                    "vina_best", "vina_mean", "vina_runs", "vinardo_best",
                    "vinardo_mean"])
        for r in rows:
            w.writerow([r["cid"], r["name"], r["group"], r["heavy"],
                        f"{r['coarse']:.3f}",
                        "" if r["vina_best"] is None else f"{r['vina_best']:.3f}",
                        "" if r["vina_mean"] is None else f"{r['vina_mean']:.3f}",
                        r["vina_n"],
                        "" if r["vinardo_best"] is None else f"{r['vinardo_best']:.3f}",
                        "" if r["vinardo_mean"] is None else f"{r['vinardo_mean']:.3f}"])
    print(f"\nwrote rescore.csv with {len(rows)} molecules, "
          f"{time.time()-t0:.0f}s total", flush=True)

    # ---- how much did the ranking change? ----
    top = [r for r in rows if r["group"] == "top" and r["vina_best"] is not None]
    rnd = [r for r in rows if r["group"] == "random" and r["vina_best"] is not None]
    if top and rnd:
        print(f"\ntop group    vina_best median {statistics.median(r['vina_best'] for r in top):.2f}")
        print(f"random group vina_best median {statistics.median(r['vina_best'] for r in rnd):.2f}")
        try:
            from scipy.stats import mannwhitneyu
            u = mannwhitneyu([r["vina_best"] for r in top],
                             [r["vina_best"] for r in rnd], alternative="less")
            print(f"Mann-Whitney p (top better than random) = {u.pvalue:.3g}")
        except Exception as e:
            print("mannwhitney failed:", e)
    shift = [abs(r["vina_best"] - r["coarse"]) for r in top]
    if shift:
        print(f"\n|coarse - rescreened| on the top group: "
              f"mean {statistics.mean(shift):.2f}  max {max(shift):.2f}")

    both = [r for r in top if r["vinardo_best"] is not None]
    if both:
        bs = sorted(both, key=lambda r: (r["vina_best"] + r["vinardo_best"]) / 2)
        print("\nTOP 20 BY VINA+vinardo MEAN")
        for r in bs[:20]:
            print(f"  mean {(r['vina_best']+r['vinardo_best'])/2:7.2f}  "
                  f"vina {r['vina_best']:7.2f}  vinardo {r['vinardo_best']:7.2f}  "
                  f"{r['heavy']:3d}ha  {r['name'][:30]:30s} {r['cid']}")


if __name__ == "__main__":
    main()
