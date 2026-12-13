import os, re, csv, glob, statistics
names = {r["chembl_id"]: r["name"] for r in csv.DictReader(open("chembl_approved.csv"))}
smiles = {r["chembl_id"]: r["smiles"] for r in csv.DictReader(open("chembl_approved.csv"))}
rows = []
for f in glob.glob("docked/*_out.pdbqt"):
    cid = os.path.basename(f).replace("_out.pdbqt", "")
    best = None
    for L in open(f, errors="ignore"):
        m = re.match(r"REMARK VINA RESULT:\s+(-?\d+\.\d+)", L)
        if m:
            v = float(m.group(1))
            if best is None or v < best: best = v
    if best is not None: rows.append((cid, best))
rows.sort(key=lambda x: x[1])
with open("docking_scores.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["chembl_id", "name", "vina_kcal_per_mol"])
    for cid, v in rows: w.writerow([cid, names.get(cid, ""), v])
print("ligands scored:", len(rows))
if rows:
    vals = [v for _, v in rows]
    print(f"best {vals[0]:.2f} | median {statistics.median(vals):.2f} | worst {vals[-1]:.2f}")
    print(f"sane (<= 0): {sum(1 for v in vals if v <= 0)}")
    print("\nTOP 20")
    for cid, v in rows[:20]:
        print(f"  {v:7.2f}  {names.get(cid,'')[:40]:40s} {cid}")
