"""Pass 8a-2: does each ligand occupy the substrate site?

The first version of this analysis (contacts.py) decomposed the interaction
energy of the poses as docked. That produced positive van der Waals terms for
two ligands, which is physically impossible for a bound complex: vina's scoring
function smooths the repulsive wall, so its top-ranked poses can place atoms
inside each other. The MM/GBSA run minimised those poses first and never saw
the clash; a per-residue energy on the raw coordinates therefore measures the
clash, not the fit.

This script asks the question in a way that cannot be corrupted by that: pure
geometry, heavy atoms only, no force field.

For each pose it reports

  - the contact residues (any heavy atom within 4.5 A of a ligand heavy atom)
  - how much of the UDP contact set it reproduces
  - the number of severe clashes (< 2.0 A between heavy atoms)
  - how buried the ligand is

The UDP-vs-drug overlap is the number that decides what the docking failure
was. A drug that touches the same residues as the substrate and still scores
badly is a chemistry problem. A drug that touches a different patch of surface
is a box problem, and the box is the thing to fix.

    .venv/bin/python footprint.py
"""
import glob
import os
import sys
import csv

import numpy as np
from rdkit import Chem

RECEPTOR = "receptor_clean.pdb"
POSES = os.environ.get("FOOTPRINT_POSES", "mmgbsa/poses_udp")
OUT = os.environ.get("FOOTPRINT_OUT", "footprint.csv")
CONTACT = 4.5   # A, heavy atom to heavy atom
# 3.0 A is below the van der Waals diameter of a carbon-carbon contact (~3.4 A),
# so a pair this close is on the repulsive wall of the Lennard-Jones curve. This
# is what produced the positive vdW terms in contacts.py: not a hard overlap,
# but many mildly repulsive contacts from an unrelaxed pose.
CLASH = 3.0


def load_receptor(path):
    res = []      # (resname, chain, resseq)
    key_of = []
    xyz = []
    for line in open(path):
        if not line.startswith("ATOM"):
            continue
        element = line[76:78].strip() or line[12:16].strip()[0]
        if element == "H":
            continue
        resname = line[17:20].strip()
        chain = line[21]
        resseq = line[22:26].strip()
        k = (resname, chain, resseq)
        if k not in res:
            res.append(k)
        key_of.append(res.index(k))
        xyz.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
    return res, np.array(key_of), np.array(xyz)


def load_ligand(path):
    mol = Chem.MolFromMolFile(path, removeHs=True)
    if mol is None:
        return None
    conf = mol.GetConformer()
    xyz = np.array([[conf.GetAtomPosition(i).x,
                     conf.GetAtomPosition(i).y,
                     conf.GetAtomPosition(i).z]
                    for i in range(mol.GetNumAtoms())])
    return xyz


def analyse(lig_xyz, res, key_of, prot_xyz):
    d = np.sqrt(((prot_xyz[:, None, :] - lig_xyz[None, :, :]) ** 2).sum(axis=2))
    min_per_res = np.full(len(res), np.inf)
    np.minimum.at(min_per_res, key_of, d.min(axis=1))
    contacts = {res[i] for i in np.where(min_per_res < CONTACT)[0]}
    clashes = int((d < CLASH).sum())
    # fraction of LIGAND atoms that are in contact, i.e. how buried the ligand
    # is. d is (protein, ligand), so the minimum is taken over axis 0.
    buried = float((d.min(axis=0) < CONTACT).mean())
    return contacts, clashes, buried, float(d.min())


def main():
    res, key_of, prot_xyz = load_receptor(RECEPTOR)
    print(f"receptor {len(res)} residues, {len(prot_xyz)} heavy atoms")

    poses = sorted(glob.glob(f"{POSES}/*.sdf"))
    if not poses:
        sys.exit(f"no poses in {POSES}")

    rows = []
    for sdf in poses:
        label = os.path.basename(sdf)[:-4]
        lig = load_ligand(sdf)
        if lig is None:
            print(f"  {label}: unreadable")
            continue
        contacts, clashes, buried, mind = analyse(lig, res, key_of, prot_xyz)
        rows.append(dict(label=label, contacts=contacts, clashes=clashes,
                         buried=buried, mind=mind, n_atoms=len(lig)))
        print(f"  {label:16s} {len(contacts):3d} contact residues  "
              f"{clashes:3d} clashes  buried {buried*100:5.1f}%  "
              f"closest {mind:.2f} A")

    ref = next((r for r in rows if r["label"] == "udp"), None)
    if ref is None:
        sys.exit("no udp pose; cannot define the substrate footprint")
    fp = ref["contacts"]
    print(f"\nUDP footprint: {len(fp)} residues")

    print("UDP contacts: " + ", ".join(
        f"{r}{s}" for r, c, s in sorted(fp, key=lambda x: int(x[2]))))

    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["label", "n_contacts", "shared_with_udp", "frac_of_udp_footprint",
                    "jaccard", "clashes", "buried_frac", "closest_A", "n_atoms"])
        for r in rows:
            shared = len(r["contacts"] & fp)
            union = len(r["contacts"] | fp)
            w.writerow([r["label"], len(r["contacts"]), shared,
                        f"{shared/len(fp):.3f}", f"{shared/union:.3f}",
                        r["clashes"], f"{r['buried']:.3f}", f"{r['mind']:.2f}",
                        r["n_atoms"]])

    print(f"\n{'ligand':16s} {'contacts':>8s} {'shared':>7s} {'of UDP':>7s} "
          f"{'jacc':>6s} {'clash':>6s}")
    for r in sorted(rows, key=lambda x: -len(x["contacts"] & fp)):
        shared = len(r["contacts"] & fp)
        union = len(r["contacts"] | fp)
        print(f"{r['label']:16s} {len(r['contacts']):8d} {shared:7d} "
              f"{100*shared/len(fp):6.1f}% {shared/union:6.2f} {r['clashes']:6d}")

    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
