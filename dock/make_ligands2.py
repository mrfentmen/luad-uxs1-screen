import os, csv, sys
from multiprocessing import Pool
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from meeko import MoleculePreparation, PDBQTWriterLegacy
RDLogger.DisableLog("rdApp.*")
os.makedirs("lig2", exist_ok=True)

rows = list(csv.DictReader(open("chembl_approved.csv")))
print("input:", len(rows), flush=True)

def biggest(m):
    fr = Chem.GetMolFrags(m, asMols=True, sanitizeFrags=True)
    return max(fr, key=lambda x: x.GetNumHeavyAtoms())

def one(rec):
    cid, name, smi = rec["chembl_id"], rec["name"], rec["smiles"]
    out = f"lig2/{cid}.pdbqt"
    if os.path.exists(out) and os.path.getsize(out) > 300:
        return (cid, name, "cached")
    try:
        m = Chem.MolFromSmiles(smi)
        if m is None: return (cid, name, "bad_smiles")
        m = biggest(m)
        nheavy = m.GetNumHeavyAtoms()
        if nheavy < 10 or nheavy > 70: return (cid, name, "size_filter")
        m = Chem.AddHs(m)
        ps = AllChem.ETKDGv3(); ps.randomSeed = 0xBEEF; ps.timeout = 20
        if AllChem.EmbedMolecule(m, ps) != 0:
            ps.useRandomCoords = True
            if AllChem.EmbedMolecule(m, ps) != 0: return (cid, name, "embed_fail")
        try: AllChem.MMFFOptimizeMolecule(m, maxIters=200)
        except Exception: pass
        setups = MoleculePreparation().prepare(m)
        s, ok, err = PDBQTWriterLegacy.write_from_mol_setup(setups[0])
        if not ok or not s: return (cid, name, f"pdbqt_fail:{err}")
        open(out, "w").write(s)
        return (cid, name, "ok")
    except Exception as e:
        return (cid, name, f"exc:{type(e).__name__}")

if __name__ == "__main__":
    with Pool(3) as p:
        res = p.map(one, rows, chunksize=20)
    from collections import Counter
    c = Counter(r[2].split(":")[0] for r in res)
    print("results:", dict(c), flush=True)
    with open("lig_manifest.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["chembl_id","name","status"]); w.writerows(res)
    print("DONE", flush=True)
