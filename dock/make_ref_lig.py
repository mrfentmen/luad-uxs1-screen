"""Convert one reference ligand SDF into a PDBQT, same path as the library.

Usage: python make_ref_lig.py UGA_ideal.sdf uga
"""
import sys
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from meeko import MoleculePreparation, PDBQTWriterLegacy

RDLogger.DisableLog("rdApp.*")


def main():
    src, stem = sys.argv[1], sys.argv[2]
    supplier = Chem.SDMolSupplier(src, removeHs=False)
    mols = [m for m in supplier if m is not None]
    if not mols:
        sys.exit(f"no readable molecule in {src}")
    mol = mols[0]
    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    mol = max(frags, key=lambda x: x.GetNumHeavyAtoms())
    heavies = mol.GetNumHeavyAtoms()
    mol = Chem.AddHs(mol)
    if mol.GetNumConformers() == 0:
        ps = AllChem.ETKDGv3()
        ps.randomSeed = 0xBEEF
        AllChem.EmbedMolecule(mol, ps)
    try:
        AllChem.MMFFOptimizeMolecule(mol, maxIters=500)
    except Exception:
        AllChem.UFFOptimizeMolecule(mol, maxIters=500)
    setup = MoleculePreparation().prepare(mol)
    text, ok, err = PDBQTWriterLegacy.write_string(setup[0])
    if not ok or not text:
        sys.exit(f"PDBQT write failed: {err}")
    out = f"{stem}.pdbqt"
    open(out, "w").write(text)
    print(f"{out}: {heavies} heavy atoms, {len(text.splitlines())} lines, "
          f"smiles {Chem.MolToSmiles(mol)}")


if __name__ == "__main__":
    main()
