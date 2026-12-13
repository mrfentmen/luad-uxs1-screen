import math, collections

lines = open("2B69.pdb").read().splitlines()
keep, centre = [], collections.defaultdict(list)
dropped = collections.Counter()

for L in lines:
    rec = L[:6]
    if rec not in ("ATOM  ", "HETATM"):
        continue
    resn = L[17:20].strip()
    alt  = L[16]
    chain= L[21]
    if alt not in (" ", "A"):
        dropped["altloc"] += 1; continue
    if resn in ("HOH", "WAT", "DOD"):
        dropped["water"] += 1; continue
    if resn in ("NAD", "UDP"):
        centre[resn].append((float(L[30:38]), float(L[38:46]), float(L[46:54])))
        dropped[resn] += 1; continue
    if resn == "MSE":
        resn = "MET"
        L = L[:17] + "MET" + L[20:]
        if L[12:16].strip() == "SE":
            L = L[:12] + " SD " + L[16:]
            L = L[:76] + " S  " + L[78:] if len(L) >= 78 else L
        L = "ATOM  " + L[6:]
    if L[12:16].strip() == "H":
        dropped["hydrogens"] += 1; continue
    keep.append(L)

# insert TER + END
keep.append("TER")
keep.append("END")

open("receptor_clean.pdb", "w").write("\n".join(keep) + "\n")
print("kept atoms:", len([k for k in keep if k[:4] in ("ATOM","HETA")]))
print("dropped:", dict(dropped))

box = {}
for name, pts in centre.items():
    n = len(pts)
    cx = sum(p[0] for p in pts)/n; cy = sum(p[1] for p in pts)/n; cz = sum(p[2] for p in pts)/n
    mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
    span = [mx[i]-mn[i] for i in range(3)]
    box[name] = dict(n=n, c=(round(cx,2), round(cy,2), round(cz,2)), span=[round(s,1) for s in span])
    print(f"{name}: {n} atoms  centre {box[name]['c']}  span {box[name]['span']}")

# combined pocket = both ligands
allpts = centre["NAD"] + centre["UDP"]
n = len(allpts)
c = tuple(round(sum(p[i] for p in allpts)/n, 2) for i in range(3))
mn = [min(p[i] for p in allpts) for i in range(3)]; mx = [max(p[i] for p in allpts) for i in range(3)]
print("COMBINED centre:", c, "span:", [round(mx[i]-mn[i],1) for i in range(3)])
import json
json.dump({"centre": c, "nanad": len(centre["NAD"]), "nu dp": 0}, open("_t.json","w"))
