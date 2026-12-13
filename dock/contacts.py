"""Pass 8a: where is each ligand actually touching the protein?

MM/GBSA (pass 6) says every drug is 50-90 kcal/mol behind UDP. That number
answers "how well does this pose score", not "is this pose in the substrate
site". A ligand can score badly while sitting in the right place, or score
badly by hanging off a lysine on the surface. Those are different failures and
only one of them means the docking failed.

This script splits the ligand-protein interaction energy residue by residue,
using the same force field and the same poses as the MM/GBSA run, so the two
results are directly comparable. For each ligand it reports:

  - vdW and Coulomb contact energy (pairs within 1.0 nm, no GB term)
  - the residues that carry the contact
  - how much of the contact lands on the residues UDP touches

The last number is the one that matters. If a drug shares most of UDP's
footprint and still scores badly, the pocket is fine and the ligand is wrong.
If it shares almost nothing, the pose is somewhere else entirely and no amount
of rescoring will help.

Plain Coulomb is used instead of the GB-corrected energy because the question
is "which residues", not "what is the free energy"; the GB solvation term is
not decomposable per residue in a way that means anything here. Absolute values
are therefore not comparable to the MM/GBSA table, only the pattern is.

    MAMBA_ROOT_PREFIX=$PWD/mamba-root ./bin/micromamba run -n ff python -u contacts.py
"""
import csv, glob, json, os, sys, time

import numpy as np
import openmm as mm
import openmm.app as app
from openmm import unit
from openmmforcefields.generators import SMIRNOFFTemplateGenerator
from pdbfixer import PDBFixer
from openff.toolkit import Molecule
from rdkit import Chem

FORCEFIELDS = ["amber14-all.xml", "implicit/obc2.xml"]
SMALL_MOLECULE_FF = "openff-2.1.0"
RECEPTOR = "receptor_clean.pdb"
POSES = os.environ.get("CONTACT_POSES", "mmgbsa/poses_udp")
RESULT_CSV = os.environ.get("CONTACT_OUT", "contacts.csv")
RESIDUE_CSV = os.environ.get("CONTACT_RES_OUT", "contacts_residues.csv")
# one JSON per ligand, so a failure costs one ligand and a rerun resumes
CACHE = os.environ.get("CONTACT_CACHE", "contacts")
CUTOFF_NM = 1.0          # pairs further apart than this are not a contact
COULOMB = 138.935456     # kJ nm / mol / e^2

KWARGS = dict(nonbondedMethod=app.CutoffNonPeriodic,
              nonbondedCutoff=2.0 * unit.nanometer)


def protein_only(path, dest="mmgbsa/receptor_atoms.pdb"):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    n = 0
    with open(path) as fh, open(dest, "w") as out:
        for line in fh:
            if line.startswith("ATOM"):
                out.write(line)
                n += 1
            elif line.startswith("TER"):
                out.write(line)
        out.write("END\n")
    if not n:
        sys.exit(f"no ATOM records in {path}")
    return dest


def pick_platform():
    for name in ("CPU", "Reference"):
        try:
            return mm.Platform.getPlatformByName(name)
        except Exception:
            continue
    return mm.Platform.getPlatformByName("Reference")


def prepare_receptor():
    rec = protein_only(RECEPTOR)
    fixer = PDBFixer(filename=rec)
    fixer.findMissingResidues()
    fixer.missingResidues = {}
    fixer.findNonstandardResidues()
    fixer.replaceNonstandardResidues()
    fixer.findMissingAtoms()
    fixer.addMissingAtoms()
    ff = app.ForceField(*FORCEFIELDS)
    mod = app.Modeller(fixer.topology, fixer.positions)
    mod.addHydrogens(ff)
    return mod.topology, mod.positions


def contact_energies(sdf, prot_topology, prot_positions, platform):
    rd = Chem.MolFromMolFile(sdf, removeHs=False)
    if rd is None:
        raise RuntimeError("cannot read pose")
    off = Molecule.from_rdkit(rd, allow_undefined_stereo=True)
    lig_top = off.to_topology().to_openmm()
    lig_pos = off.conformers[0].to("nanometer").magnitude * unit.nanometer
    n_prot = prot_topology.getNumAtoms()

    ff = app.ForceField(*FORCEFIELDS)
    tgen = SMIRNOFFTemplateGenerator(forcefield=SMALL_MOLECULE_FF, molecules=[off])
    ff.registerTemplateGenerator(tgen.generator)

    modeller = app.Modeller(prot_topology, prot_positions)
    modeller.add(lig_top, lig_pos)
    system = ff.createSystem(modeller.topology, **KWARGS)

    # take the coordinates the MM/GBSA run would have used: the input pose,
    # not a new minimisation, so this describes the docking output itself
    # Modeller.positions is a Quantity wrapping a list of Vec3; value_in_unit
    # hands back that list, not an array, so it has to be converted before
    # any broadcasting
    pos = np.array(modeller.positions.value_in_unit(unit.nanometer), dtype=float)
    p_xyz, l_xyz = pos[:n_prot], pos[n_prot:]

    nb = [f for f in system.getForces() if isinstance(f, mm.NonbondedForce)]
    if len(nb) != 1:
        raise RuntimeError(f"expected 1 NonbondedForce, found {len(nb)}")
    nb = nb[0]
    chg = np.zeros(nb.getNumParticles())
    sig = np.zeros(nb.getNumParticles())
    eps = np.zeros(nb.getNumParticles())
    for i in range(nb.getNumParticles()):
        q, s, e = nb.getParticleParameters(i)
        chg[i] = q.value_in_unit(unit.elementary_charge)
        sig[i] = s.value_in_unit(unit.nanometer)
        eps[i] = e.value_in_unit(unit.kilojoule_per_mole)

    csig, ceps, cchg = sig[:n_prot], eps[:n_prot], chg[:n_prot]
    lsig, leps, lchg = sig[n_prot:], eps[n_prot:], chg[n_prot:]

    d = p_xyz[:, None, :] - l_xyz[None, :, :]
    r = np.sqrt((d ** 2).sum(axis=2))
    r[r < 1e-6] = 1e-6   # guard against a coincident atom pair

    s_ij = 0.5 * (csig[:, None] + lsig[None, :])
    e_ij = np.sqrt(ceps[:, None] * leps[None, :])
    sr6 = (s_ij / r) ** 6
    lj = 4.0 * e_ij * (sr6 ** 2 - sr6)

    qq = COULOMB * (cchg[:, None] * lchg[None, :]) / r
    # smooth both to zero at the cutoff so nothing jumps
    mask = r < CUTOFF_NM
    lj = np.where(mask, lj, 0.0)
    qq = np.where(mask, qq, 0.0)

    per_atom = lj.sum(axis=1) / 4.184, qq.sum(axis=1) / 4.184

    # map protein atoms to residues
    residues = list(modeller.topology.residues())
    res_index = []
    for atom in modeller.topology.atoms():
        if atom.index >= n_prot:
            break
        res_index.append(atom.residue.index)
    res_index = np.array(res_index)

    rows = []
    for ri in np.unique(res_index):
        sel = res_index == ri
        lj_r = float((lj[sel, :]).sum() / 4.184)
        qq_r = float((qq[sel, :]).sum() / 4.184)
        if abs(lj_r) + abs(qq_r) < 0.05:
            continue
        res = residues[ri]
        rows.append(dict(resseq=res.id, resname=res.name,
                         vdw_kcal=lj_r, coul_kcal=qq_r, total_kcal=lj_r + qq_r))
    rows.sort(key=lambda d: d["total_kcal"])

    lig_atoms = l_xyz
    min_d = np.sqrt(((p_xyz[:, None, :] - lig_atoms[None, :, :]) ** 2).sum(axis=2)).min(axis=0)
    buried = int((min_d < 0.45).sum())

    return dict(vdw_kcal=per_atom[0].sum(), coul_kcal=per_atom[1].sum(),
                total_kcal=per_atom[0].sum() + per_atom[1].sum(),
                n_lig_atoms=len(l_xyz), buried_atoms=buried,
                n_contact_res=len(rows), residues=rows)


def main():
    prot_topology, prot_positions = prepare_receptor()
    platform = pick_platform()
    print(f"receptor {prot_topology.getNumAtoms()} atoms with H, "
          f"platform {platform.getName()}, cutoff {CUTOFF_NM} nm\n")

    poses = sorted(glob.glob(f"{POSES}/*.sdf"))
    if not poses:
        sys.exit(f"no poses in {POSES}")

    os.makedirs(CACHE, exist_ok=True)
    results = {}
    for sdf in poses:
        label = os.path.basename(sdf)[:-4]
        cache = os.path.join(CACHE, f"{label}.json")
        if os.path.exists(cache):
            with open(cache) as fh:
                results[label] = json.load(fh)
            print(f"  {label:16s} cached", flush=True)
            continue
        t0 = time.time()
        r = contact_energies(sdf, prot_topology, prot_positions, platform)
        with open(cache, "w") as fh:
            json.dump(r, fh)
        results[label] = r
        print(f"  {label:16s} vdW {r['vdw_kcal']:8.2f}  Coul {r['coul_kcal']:8.2f}  "
              f"sum {r['total_kcal']:8.2f}  {r['n_contact_res']:3d} residues  "
              f"buried {r['buried_atoms']}/{r['n_lig_atoms']} atoms  "
              f"({time.time()-t0:.0f}s)", flush=True)

    # UDP defines the substrate footprint
    ref = results.get("udp")
    if ref is None:
        print("\nWARNING: no udp.sdf pose, footprint overlap cannot be computed")
        ref_set = set()
    else:
        ref_set = {(d["resname"], d["resseq"]) for d in ref["residues"]
                   if d["total_kcal"] < -0.5}
        print(f"\nUDP footprint: {len(ref_set)} residues carrying more than "
              f"0.5 kcal/mol of contact")

    with open(RESULT_CSV, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["label", "vdw_kcal", "coul_kcal", "total_kcal", "n_contact_res",
                    "n_lig_atoms", "buried_atoms", "buried_frac",
                    "shared_residues", "udp_footprint_frac", "jaccard"])
        for label, r in results.items():
            mine = {(d["resname"], d["resseq"]) for d in r["residues"]
                    if d["total_kcal"] < -0.5}
            shared = len(mine & ref_set)
            frac = shared / len(ref_set) if ref_set else float("nan")
            jac = (shared / len(mine | ref_set)) if (mine or ref_set) else float("nan")
            w.writerow([label, f"{r['vdw_kcal']:.2f}", f"{r['coul_kcal']:.2f}",
                        f"{r['total_kcal']:.2f}", r["n_contact_res"],
                        r["n_lig_atoms"], r["buried_atoms"],
                        f"{r['buried_atoms']/r['n_lig_atoms']:.3f}",
                        shared, f"{frac:.3f}", f"{jac:.3f}"])

    with open(RESIDUE_CSV, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["label", "resname", "resseq", "vdw_kcal", "coul_kcal",
                    "total_kcal", "in_udp_footprint"])
        for label, r in results.items():
            for d in r["residues"]:
                w.writerow([label, d["resname"], d["resseq"], f"{d['vdw_kcal']:.3f}",
                            f"{d['coul_kcal']:.3f}", f"{d['total_kcal']:.3f}",
                            int((d["resname"], d["resseq"]) in ref_set)])

    print(f"\nwrote {RESULT_CSV} and {RESIDUE_CSV}")
    print("\ntop 8 residues per ligand:")
    for label, r in results.items():
        top = ", ".join(f"{d['resname']}{d['resseq']}({d['total_kcal']:.1f})"
                        for d in r["residues"][:8])
        print(f"  {label:16s} {top}")


if __name__ == "__main__":
    main()
