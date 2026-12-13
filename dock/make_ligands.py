import os, csv, sys
from multiprocessing import Pool
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
RDLogger.DisableLog("rdApp.*")
os.makedirs("lig", exist_ok=True)

rows = list(csv.DictReader(open("chembl_approved.csv")))
print("input drugs:", len(rows))

def one(rec):
    cid, name, smi = rec["chembl_id"], rec["name"], rec["smiles"]
    out = f"lig/{cid}.pdbqt"
    if os.path.exists(out) and os.path.getsize(out) > 200:
        return (cid, name, "cached")
    m = Chem.MolFromSmiles(smi)
    if m is None: return (cid, name, "bad_smiles")
    m = Chem.AddHs(m)
    ps = AllChem.ETKDGv3(); ps.randomSeed = 0xBEEF
    if AllChem.EmbedMolecule(m, ps) != 0:
        ps.useRandomCoords = True
        if AllChem.EmbedMolecule(m, ps) != 0: return (cid, name, "embed_fail")
    try: AllChem.MMFFOptimizeMolecule(m, maxIters=200)
    except Exception: pass
    sdf = f"lig/{cid}.sdf"
    w = Chem.SDWriter(sdf); w.write(m); w.close()
    import subprocess
    r = subprocess.run([".venv/bin/mk_prepare_ligand.py","-i",sdf,"-o",out],
                       capture_output=True, text=True)
    if not os.path.exists(out): return (cid, name, "pdbqt_fail")
    os.remove(sdf)
    return (cid, name, "ok")

if __name__ == "__main__":
    with Pool(2) as p:
        res = p.map(one, rows, chunksize=25)
    from collections import Counter
    c = Counter(r[2] for r in res)
    print("results:", dict(c))
    with open("lig_manifest.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["chembl_id","name","status"]); w.writerows(res)
