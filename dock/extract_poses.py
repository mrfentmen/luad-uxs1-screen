"""Convert docked PDBQT poses to SDF for the force-field run.

Runs in the main venv (meeko lives there). The MM/GBSA script runs in the conda
environment, which cannot read PDBQT, so the handover format is SDF.
"""
import os
import sys

from meeko import PDBQTMolecule, RDKitMolCreate
from rdkit import Chem

# Two pose sets. The first was every ligand in whatever pocket its score came
# from, which mixed sites. The second puts all seven in the UDP site at the
# derived box, so MM/GBSA compares like with like.
SETS = {
    "mixed": [
        ("nad2b69", "nad_out.pdbqt"),
        ("udp2b69", "udp_out.pdbqt"),
        ("dabrafenib", "resc/CHEMBL2028663_vina_s42.pdbqt"),
        ("bictegravir", "resc/CHEMBL3989867_vina_s42.pdbqt"),
        ("dolutegravir", "resc/CHEMBL1213165_vina_s42.pdbqt"),
        ("lumacaftor", "resc/CHEMBL2103870_vina_s42.pdbqt"),
        ("plantainosideD", "lig_ref/plantainosideD_out.pdbqt"),
    ],
    "udp_derived": [
        ("udp", "final_out/REF_udp2b69.pdbqt"),
        ("nad", "final_out/nad_udp2b69.pdbqt"),
        ("plantainosideD", "final_out/plantainosideD_udp2b69.pdbqt"),
        ("dabrafenib", "final_out/CHEMBL2028663_udp2b69.pdbqt"),
        ("bictegravir", "final_out/CHEMBL3989867_udp2b69.pdbqt"),
        ("dolutegravir", "final_out/CHEMBL1213165_udp2b69.pdbqt"),
        ("lumacaftor", "final_out/CHEMBL2103870_udp2b69.pdbqt"),
    ],
}

SET = os.environ.get("POSE_SET", "mixed")
TARGETS = SETS[SET]
OUT = os.environ.get("POSE_OUT", "mmgbsa/poses")


def main():
    os.makedirs(OUT, exist_ok=True)
    made = 0
    for label, path in TARGETS:
        if not os.path.exists(path):
            print(f"  skip {label}: no {path}")
            continue
        pm = PDBQTMolecule.from_file(path, skip_typing=True)
        mols = RDKitMolCreate.from_pdbqt_mol(pm)
        if not mols:
            print(f"  skip {label}: meeko returned nothing")
            continue
        mol = mols[0]
        mol.SetProp("_Name", label)
        dest = f"{OUT}/{label}.sdf"
        w = Chem.SDWriter(dest)
        w.write(mol, confId=0)  # conformer 0 is the top Vina pose
        w.close()
        print(f"  {label:16s} {mol.GetNumAtoms():3d} atoms -> {dest}")
        made += 1
    print(f"wrote {made} poses")


if __name__ == "__main__":
    main()
