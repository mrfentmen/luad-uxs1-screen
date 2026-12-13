"""Convert one SMILES into a docking-ready PDBQT.

Same path as the ChEMBL library (largest fragment, ETKDGv3, MMFF, meeko), so a
reference compound is scored on exactly the same footing as the screened set.

Usage: python smiles_to_pdbqt.py "CCO" ethanol [outdir]
"""
import os
import sys
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from meeko import MoleculePreparation, PDBQTWriterLegacy

RDLogger.DisableLog("rdApp.*")


def prep(smiles, name, outdir="lig_ref"):
    os.makedirs(outdir, exist_ok=True)
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise SystemExit(f"bad SMILES for {name}")
    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    mol = max(frags, key=lambda x: x.GetNumHeavyAtoms())
    heavies = mol.GetNumHeavyAtoms()
    mol = Chem.AddHs(mol)
    ps = AllChem.ETKDGv3()
    ps.randomSeed = 0xBEEF
    ps.timeout = 60
    if AllChem.EmbedMolecule(mol, ps) != 0:
        ps.useRandomCoords = True
        if AllChem.EmbedMolecule(mol, ps) != 0:
            raise SystemExit(f"embedding failed for {name}")
    try:
        AllChem.MMFFOptimizeMolecule(mol, maxIters=500)
    except Exception:
        pass
    setup = MoleculePreparation().prepare(mol)
    text, ok, err = PDBQTWriterLegacy.write_string(setup[0])
    if not ok or not text:
        raise SystemExit(f"meeko failed for {name}: {err}")
    path = os.path.join(outdir, f"{name}.pdbqt")
    open(path, "w").write(text)
    print(f"{path}: {heavies} heavy atoms, {len(text.splitlines())} lines")
    return path


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    prep(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "lig_ref")
