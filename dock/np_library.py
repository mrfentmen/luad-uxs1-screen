"""Build the library that should have been used in the first place.

Pass 5d established that a 3,417-molecule approved-drug set contains 3 molecules
within relaxed property tolerance of NAD and 36 of UDP. The pocket is built for
nucleotides; the library was built for human pharmacology. This pulls ChEMBL's
natural-product records instead, which are rich in glycosides, nucleotides and
sugar-bearing scaffolds.

Writes np_library.csv with chembl_id, name, smiles, heavy atoms, logp.
"""
import csv, json, sys, time, urllib.parse, urllib.request

from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")

BASE = "https://www.ebi.ac.uk/chembl/api/data/molecule.json"
OUT = "np_library.csv"
MAX_RECORDS = 4000
PAGE = 1000

# sizes that can physically occupy a UDP-sugar site
HAC_MIN, HAC_MAX = 18, 46
LOGP_MAX = 2.5


def fetch(offset):
    q = urllib.parse.urlencode({
        "natural_product": 1,
        "limit": PAGE,
        "offset": offset,
    })
    url = f"{BASE}?{q}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.loads(r.read().decode())
        except Exception as exc:
            if attempt == 2:
                print(f"  fetch failed at {offset}: {exc}", flush=True)
                return None
            time.sleep(2 * (attempt + 1))


def main():
    rows, seen = [], set()
    offset = 0
    while offset < MAX_RECORDS:
        data = fetch(offset)
        if not data or not data.get("molecules"):
            break
        mols = data["molecules"]
        for m in mols:
            cid = m.get("molecule_chembl_id")
            if not cid or cid in seen:
                continue
            struct = m.get("molecule_structures") or {}
            smi = struct.get("canonical_smiles")
            if not smi:
                continue
            mol = Chem.MolFromSmiles(smi)
            if mol is None:
                continue
            frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
            mol = max(frags, key=lambda x: x.GetNumHeavyAtoms())
            hac = mol.GetNumHeavyAtoms()
            logp = Descriptors.MolLogP(mol)
            if not (HAC_MIN <= hac <= HAC_MAX) or logp > LOGP_MAX:
                continue
            seen.add(cid)
            rows.append(dict(
                chembl_id=cid,
                name=(m.get("pref_name") or "").strip(),
                smiles=Chem.MolToSmiles(mol),
                hac=hac,
                hbd=Lipinski.NumHDonors(mol),
                hba=Lipinski.NumHAcceptors(mol),
                rot=Lipinski.NumRotatableBonds(mol),
                logp=round(logp, 2),
                rings=rdMolDescriptors.CalcNumRings(mol),
                # count sugar-like pyranose rings: the motif a UDP-sugar
                # epimerase should actually care about
                pyranose=sum(1 for r in mol.GetRingInfo().AtomRings()
                             if len(r) == 6 and any(
                                 mol.GetAtomWithIdx(i).GetSymbol() == "O" for i in r)),
            ))
        offset += PAGE
        print(f"  {offset} records scanned, {len(rows)} kept", flush=True)
        if len(mols) < PAGE:
            break

    if not rows:
        sys.exit("no molecules fetched")

    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    with_sugar = sum(1 for r in rows if r["pyranose"] >= 1)
    print(f"\nwrote {OUT}: {len(rows)} natural products")
    print(f"  {with_sugar} carry at least one six-membered oxygen ring (sugar-like)")
    print(f"  median heavy atoms {sorted(r['hac'] for r in rows)[len(rows)//2]}")


if __name__ == "__main__":
    main()
