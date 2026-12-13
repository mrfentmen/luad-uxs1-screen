import os, csv, sys, time
from multiprocessing import Pool
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from meeko import MoleculePreparation, PDBQTWriterLegacy
RDLogger.DisableLog("rdApp.*")
os.makedirs("lig3", exist_ok=True)
ROWS = list(csv.DictReader(open("chembl_approved.csv")))

def prep_one(rec):
    cid, name, smi = rec["chembl_id"], rec["name"], rec["smiles"]
    out = f"lig3/{cid}.pdbqt"
    if os.path.exists(out) and os.path.getsize(out) > 300:
        return (cid, name, "cached")
    try:
        m = Chem.MolFromSmiles(smi)
        if m is None: return (cid, name, "bad_smiles")
        fr = Chem.GetMolFrags(m, asMols=True, sanitizeFrags=True)
        m = max(fr, key=lambda x: x.GetNumHeavyAtoms())
        n = m.GetNumHeavyAtoms()
        if n < 10 or n > 70: return (cid, name, "size_filter")
        m = Chem.AddHs(m)
        ps = AllChem.ETKDGv3(); ps.randomSeed = 0xBEEF; ps.timeout = 15
        if AllChem.EmbedMolecule(m, ps) != 0:
            ps.useRandomCoords = True
            if AllChem.EmbedMolecule(m, ps) != 0: return (cid, name, "embed_fail")
        try: AllChem.MMFFOptimizeMolecule(m, maxIters=200)
        except Exception: pass
        setups = MoleculePreparation().prepare(m)
        s, ok, err = PDBQTWriterLegacy.write_string(setups[0])
        if not ok or not s: return (cid, name, f"pdbqt_fail:{err}")
        open(out, "w").write(s)
        return (cid, name, "ok")
    except Exception as e:
        return (cid, name, f"exc:{type(e).__name__}:{e}")

if __name__ == "__main__":
    t0 = time.time()
    sample = [prep_one(r) for r in ROWS[:20]]
    dt = time.time() - t0
    print(f"sample 20 done in {dt:.1f}s -> est full {dt/20*len(ROWS)/60:.1f} min single-core", flush=True)
    from collections import Counter
    print("sample:", dict(Counter(x[2].split(':')[0] for x in sample)), flush=True)
    if sum(1 for x in sample if x[2] in ("ok","cached")) >= 15:
        with Pool(3) as p:
            res = p.map(prep_one, ROWS, chunksize=20)
        print("results:", dict(Counter(r[2].split(':')[0] for r in res)), flush=True)
        with open("lig_manifest.csv","w",newline="") as f:
            w=csv.writer(f); w.writerow(["chembl_id","name","status"]); w.writerows(res)
        print("DONE", flush=True)
    else:
        for x in sample[:20]: print("  FAIL", x)
        print("ABORTED - sample failures", flush=True)
