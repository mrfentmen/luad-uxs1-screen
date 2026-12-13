import os, re, csv, glob, statistics
from rdkit import Chem, RDLogger
RDLogger.DisableLog("rdApp.*")
meta = {}
for r in csv.DictReader(open("chembl_approved.csv")):
    meta[r["chembl_id"]] = r
rows = []
for f in glob.glob("docked/*_out.pdbqt"):
    cid = os.path.basename(f).replace("_out.pdbqt", "")
    best = None
    for L in open(f, errors="ignore"):
        m = re.match(r"REMARK VINA RESULT:\s+(-?\d+\.\d+)", L)
        if m:
            v = float(m.group(1))
            if best is None or v < best: best = v
    if best is None or best > 0: continue
    smi = meta.get(cid, {}).get("smiles", "")
    mol = Chem.MolFromSmiles(smi) if smi else None
    if mol is None: continue
    fr = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    big = max(fr, key=lambda x: x.GetNumHeavyAtoms())
    n = big.GetNumHeavyAtoms()
    if n < 10: continue
    rows.append(dict(cid=cid, name=meta.get(cid,{}).get("name",""),
                     score=best, heavy=n, le=best/n,
                     key=Chem.MolToInchiKey(big)))
print("sane molecules:", len(rows))

# dedupe by InChIKey, keep best score per molecule
best_by_key = {}
for r in rows:
    k = r["key"][:14]  # first block: connectivity
    if k not in best_by_key or r["score"] < best_by_key[k]["score"]:
        best_by_key[k] = r
uniq = sorted(best_by_key.values(), key=lambda x: x["score"])
print("unique molecules:", len(uniq))
vals = [r["score"] for r in uniq]
print(f"median {statistics.median(vals):.2f} | best {vals[0]:.2f}")
print(f"score < -10: {sum(1 for v in vals if v < -10)}   < -11: {sum(1 for v in vals if v < -11)}")

print("\nTOP 15 BY SCORE (deduped)")
for r in uniq[:15]:
    print(f"  {r['score']:7.2f}  LE {r['le']:.3f}  {r['heavy']:3d}ha  {r['name'][:34]:34s} {r['cid']}")

print("\nTOP 15 BY LIGAND EFFICIENCY (score/heavy atom)")
for r in sorted(uniq, key=lambda x: x["le"])[:15]:
    print(f"  LE {r['le']:.3f}  {r['score']:7.2f}  {r['heavy']:3d}ha  {r['name'][:34]:34s} {r['cid']}")

nuc = ["GEMCITABINE","CYTARABINE","FLUDARABINE","CLADRIBINE","NELARABINE","TENOFOVIR",
       "EMTRICITABINE","LAMIVUDINE","AZACITIDINE","DECITABINE","RIBAVIRIN","SOFOSBUVIR",
       "REMDESIVIR","CAPECITABINE","ZIDOVUDINE","ABACAVIR","ENTECAVIR","MYCOPHENOLATE",
       "METHOTREXATE","PEMETREXED"]
print("\nNUCLEOSIDE/NUCLEOTIDE DRUGS - where did they land?")
rank = {r["cid"]: i+1 for i, r in enumerate(uniq)}
scoremap = {r["cid"]: r for r in uniq}
for nm in nuc:
    hits = [r for r in uniq if r["name"].upper().startswith(nm)]
    if not hits: print(f"  {nm:16s} not in set"); continue
    r = hits[0]
    pct = 100*(1 - (rank[r['cid']]-1)/len(uniq))
    print(f"  {nm:16s} {r['score']:7.2f}  rank {rank[r['cid']]:5d}/{len(uniq)}  (better than {pct:.0f}%)")
