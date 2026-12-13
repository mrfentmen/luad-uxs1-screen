import json, urllib.request, time, csv, sys
BASE="https://www.ebi.ac.uk/chembl/api/data/molecule.json"
rows=[]; off=0; lim=1000; total=None
while True:
    url=f"{BASE}?max_phase=4&limit={lim}&offset={off}&only=molecule_chembl_id,pref_name,molecule_structures"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                d=json.load(r); break
        except Exception as e:
            print("retry",off,attempt,e, file=sys.stderr); time.sleep(3)
    else:
        break
    pm=d.get("page_meta",{}); total=pm.get("total_count")
    for m in d.get("molecules",[]):
        st=m.get("molecule_structures") or {}
        smi=st.get("canonical_smiles")
        if smi: rows.append((m.get("molecule_chembl_id"), m.get("pref_name") or "", smi))
    off+=lim
    print(f"  fetched {len(rows)} / {total}", file=sys.stderr)
    if total and off>=total: break
    if not d.get("molecules"): break
with open("chembl_approved.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["chembl_id","name","smiles"]); w.writerows(rows)
print("WROTE", len(rows), "approved drugs")
