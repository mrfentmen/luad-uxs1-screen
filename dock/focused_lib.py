"""Focused library test: a congeneric series around the published UXS1 hit.

Plantainoside D (CHEMBL452413) was reported as a UXS1-targeting agent from a
Glide XP screen of a natural-product library. Comparing it to 3,000 diverse drugs
mixes up chemistry and size, so this instead pulls the ChEMBL series around it
(Tanimoto >= 60%) and asks a sharper question:

    inside one chemical series that share a scaffold, does the scoring function
    rank the literature hit near the top, or in the middle?

A series has the same size and shape range, so a good score there means the
function is reacting to complementarity rather than to bulk.

Docked into the validated 2B69 UDP site (crystal UDP redocks to 0.70 A).
"""
import csv, json, os, re, statistics, subprocess, sys, time, urllib.parse
from multiprocessing import Pool

sys.path.insert(0, ".")
from smiles_to_pdbqt import prep

REF_SMILES = ("OC[C@H]1O[C@@H](O[C@H]2[C@H](O)[C@@H](COC(=O)/C=C/c3ccc(c(c3)O)O)"
              "O[C@H]([C@@H]2O)OCCc2ccc(c(c2)O)O)[C@@H]([C@H]([C@@H]1O)O)O")
REF_ID = "CHEMBL452413"
TANIMOTO = 60
BOX = ["--center_x", "50.48", "--center_y", "21.14", "--center_z", "23.36",
       "--size_x", "18", "--size_y", "18", "--size_z", "18"]
VINA = "./vina"


def fetch_series():
    enc = urllib.parse.quote(REF_SMILES, safe="")
    url = (f"https://www.ebi.ac.uk/chembl/api/data/similarity/{enc}/"
           f"{TANIMOTO}.json?limit=1000")
    out = subprocess.run(["curl", "-fsS", url], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"ChEMBL fetch failed: {out.stderr[:200]}")
    data = json.loads(out.stdout)
    rows = []
    for m in data.get("molecules", []):
        smi = (m.get("molecule_structures") or {}).get("canonical_smiles")
        if not smi:
            continue
        rows.append(dict(cid=m["molecule_chembl_id"],
                         name=m.get("pref_name") or "",
                         smiles=smi,
                         similarity=m.get("similarity")))
    for r in rows:
        try:
            r["similarity"] = float(r["similarity"])
        except (TypeError, ValueError):
            r["similarity"] = 0.0
    rows.sort(key=lambda r: -r["similarity"])
    return rows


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


def dock(row):
    cid = row["cid"]
    lig = f"lig_series/{cid}.pdbqt"
    if not os.path.exists(lig):
        try:
            prep(row["smiles"], cid, outdir="lig_series")
        except SystemExit:
            return (cid, None)
    out = f"series_out/{cid}.pdbqt"
    got = parse_best(out)
    if got is not None:
        return (cid, got)
    cmd = ([VINA, "--receptor", "rec.pdbqt", "--ligand", lig] + BOX +
           ["--exhaustiveness", "8", "--num_modes", "1", "--seed", "42",
            "--cpu", "1", "--max_evals", "50000", "--out", out])
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=600)
    except subprocess.TimeoutExpired:
        return (cid, None)
    return (cid, parse_best(out))


def main():
    os.makedirs("lig_series", exist_ok=True)
    os.makedirs("series_out", exist_ok=True)
    rows = fetch_series()
    print(f"series at Tanimoto >= {TANIMOTO}%: {len(rows)} molecules", flush=True)
    if not any(r["cid"] == REF_ID for r in rows):
        print(f"  WARNING: reference {REF_ID} not in the fetched series")

    t0 = time.time()
    scores = {}
    with Pool(4) as pool:
        for i, (cid, val) in enumerate(pool.imap_unordered(dock, rows, chunksize=1), 1):
            scores[cid] = val
            if i % 20 == 0:
                print(f"  {i}/{len(rows)}  {time.time()-t0:.0f}s", flush=True)

    got = [(r, scores.get(r["cid"])) for r in rows if scores.get(r["cid"]) is not None]
    got.sort(key=lambda x: x[1])
    with open("focused_series.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "chembl_id", "name", "similarity", "vina_udp_site"])
        for i, (r, v) in enumerate(got, 1):
            w.writerow([i, r["cid"], r["name"], r["similarity"], f"{v:.3f}"])

    print(f"\ndocked {len(got)}/{len(rows)} in {time.time()-t0:.0f}s")
    vals = [v for _, v in got]
    print(f"series median {statistics.median(vals):.2f}  best {min(vals):.2f}")
    rank = next((i for i, (r, _) in enumerate(got, 1) if r["cid"] == REF_ID), None)
    if rank:
        pct = 100 * (1 - (rank - 1) / len(got))
        print(f"\nPLANTAINOSIDE D ({REF_ID}): {scores[REF_ID]:.2f} kcal/mol, "
              f"rank {rank}/{len(got)}, better than {pct:.0f}% of its own series")
    print("\nTOP 10 OF THE SERIES")
    for i, (r, v) in enumerate(got[:10], 1):
        print(f"  {i:2d} {v:7.2f}  {r['name'][:30]:30s} {r['cid']}  sim {r['similarity']}")


if __name__ == "__main__":
    main()
