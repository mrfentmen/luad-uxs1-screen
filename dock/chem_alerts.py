"""Pass 8c: are the survivors chemistry or artifacts?

Every compound this project has shortlisted is a large, greasy, polyphenolic
molecule, which is also the description of the compounds that show up in every
screen ever run. RDKit ships the standard structural-alert catalogs, so instead
of arguing about it in prose this checks each ligand against them.

PAINS (Baell & Holloway) flags substructures that have produced false positives
across many assay formats. Brenk flags reactive and metabolically unstable
groups. NIH flags the older, blunter version of the same idea. A hit here is not
proof of an artifact, but a PAINS hit that also scores well in a docking run is
the single most likely explanation for the result.

Also prints the property profile, because the shortlist is what "greasy and
large" looks like numerically.

    .venv/bin/python chem_alerts.py

Reads the poses already extracted for MM/GBSA. No network, no docking.
"""
import glob
import os
import sys

from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit.Chem.FilterCatalog import FilterCatalog, FilterCatalogParams

POSES = os.environ.get("CONTACT_POSES", "mmgbsa/poses_udp")


def build_catalogs():
    out = {}
    for name in ("PAINS", "BRENK", "NIH"):
        p = FilterCatalogParams()
        p.AddCatalog(getattr(FilterCatalogParams.FilterCatalogs, name))
        out[name] = FilterCatalog(p)
    return out


def properties(mol):
    return dict(
        mw=Descriptors.MolWt(mol),
        logp=Descriptors.MolLogP(mol),
        tpsa=Descriptors.TPSA(mol),
        hbd=rdMolDescriptors.CalcNumHBD(mol),
        hba=rdMolDescriptors.CalcNumHBA(mol),
        rotb=rdMolDescriptors.CalcNumRotatableBonds(mol),
        rings=rdMolDescriptors.CalcNumRings(mol),
        arom=rdMolDescriptors.CalcNumAromaticRings(mol),
        fracsp3=rdMolDescriptors.CalcFractionCSP3(mol),
    )


def main():
    catalogs = build_catalogs()
    poses = sorted(glob.glob(f"{POSES}/*.sdf"))
    if not poses:
        sys.exit(f"no poses in {POSES}")

    rows = []
    for sdf in poses:
        label = os.path.basename(sdf)[:-4]
        mol = Chem.MolFromMolFile(sdf, removeHs=True)
        if mol is None:
            print(f"  {label}: unreadable")
            continue
        alerts = {}
        for name, cat in catalogs.items():
            hits = [m.GetDescription() for m in cat.GetMatches(mol)]
            alerts[name] = hits
        rows.append((label, mol, alerts, properties(mol)))

    hdr = (f"{'ligand':16s} {'MW':>6s} {'logP':>6s} {'TPSA':>6s} {'HBD':>4s} "
           f"{'HBA':>4s} {'rotB':>5s} {'fsp3':>5s}  alerts")
    print(hdr)
    print("-" * len(hdr))
    total = {"PAINS": 0, "BRENK": 0, "NIH": 0}
    for label, mol, alerts, pr in rows:
        flags = " ".join(f"{k}:{len(v)}" for k, v in alerts.items())
        for k, v in alerts.items():
            if v:
                total[k] += 1
        print(f"{label:16s} {pr['mw']:6.1f} {pr['logp']:6.2f} {pr['tpsa']:6.1f} "
              f"{pr['hbd']:4d} {pr['hba']:4d} {pr['rotb']:5d} {pr['fracsp3']:5.2f}  {flags}")

    print()
    for label, mol, alerts, pr in rows:
        if any(alerts.values()):
            print(f"{label}:")
            for k, hits in alerts.items():
                if hits:
                    print(f"  {k}: {', '.join(hits)}")

    print()
    print("compounds with at least one hit: "
          + ", ".join(f"{k} {v}/{len(rows)}" for k, v in total.items()))

    only = [l for l, m, a, p in rows if any(a.values())]
    if len(only) == len(rows):
        print("every ligand in the set carries a structural alert; the catalogs "
              "cannot separate them, which is itself the finding")
    else:
        print(f"flagged: {', '.join(only)}")


if __name__ == "__main__":
    main()
