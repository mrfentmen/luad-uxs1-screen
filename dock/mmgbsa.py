"""MM/GBSA, the thing passes 1-4 could not do.

Runs inside the conda environment, which is the only place a ligand force field
exists on this machine:

    MAMBA_ROOT_PREFIX=$PWD/mamba-root ./bin/micromamba run -n ff python mmgbsa.py

Single-trajectory protocol:
  1. build the complex, protein with amber14SB and ligand with OpenFF
  2. minimise the complex in implicit solvent (OBC2)
  3. evaluate E(complex), E(protein) and E(ligand) at the SAME minimised
     coordinates, no further minimisation
  4. dG = E(complex) - E(protein) - E(ligand)

Step 3 is what makes it single-trajectory: the partners are never relaxed away
from each other, so no spurious strain term enters. The price is that no
conformational entropy is accounted for, and dG is a ranking aid, not a Kd.

Known limitation, printed with the results: OpenMM assigns default OBC2 radii to
ligand atoms because no per-atom GB radii were fitted for them. That affects
absolute values. Everything is treated identically, so relative order is the
only thing worth reading.
"""
import csv, glob, os, sys, time, traceback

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
POSES = os.environ.get("MMGBSA_POSES", "mmgbsa/poses")
RESULT_CSV = os.environ.get("MMGBSA_OUT", "mmgbsa_results.csv")

# OpenMM 8.6 removed the implicitSolvent argument from createSystem(); under this
# version implicit/obc2.xml is a Script that finds the NonbondedForce and adds the
# GB force itself, so naming the file is the whole job.
KWARGS = dict(nonbondedMethod=app.CutoffNonPeriodic,
              nonbondedCutoff=2.0 * unit.nanometer)

PROTEIN_FF = "amber14-all.xml"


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


def minimised_energy(system, positions, platform, label, max_iter=600):
    integ = mm.LangevinMiddleIntegrator(300 * unit.kelvin,
                                        1 / unit.picosecond,
                                        2 * unit.femtosecond)
    ctx = mm.Context(system, integ, platform)
    ctx.setPositions(positions)
    mm.LocalEnergyMinimizer.minimize(ctx, maxIterations=max_iter)
    state = ctx.getState(getEnergy=True, getPositions=True)
    e = state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
    pos = state.getPositions(asNumpy=True)
    return e, pos


def single_point(system, positions, platform):
    integ = mm.VerletIntegrator(1 * unit.femtosecond)
    ctx = mm.Context(system, integ, platform)
    ctx.setPositions(positions)
    return ctx.getState(getEnergy=True).getPotentialEnergy().value_in_unit(
        unit.kilojoule_per_mole)


def run_one(label, sdf, prot_topology, prot_positions, platform):
    rd = Chem.MolFromMolFile(sdf, removeHs=False)
    if rd is None:
        raise RuntimeError("cannot read pose")
    off = Molecule.from_rdkit(rd, allow_undefined_stereo=True)
    lig_top = off.to_topology().to_openmm()
    lig_pos = off.conformers[0].to("nanometer").magnitude * unit.nanometer

    n_prot = prot_topology.getNumAtoms()

    def forcefield_with_ligand():
        ff = app.ForceField(*FORCEFIELDS)
        tgen = SMIRNOFFTemplateGenerator(
            forcefield=SMALL_MOLECULE_FF, molecules=[off])
        ff.registerTemplateGenerator(tgen.generator)
        return ff

    modeller = app.Modeller(prot_topology, prot_positions)
    modeller.add(lig_top, lig_pos)
    full_top = modeller.topology
    full_pos = modeller.positions

    sys_full = forcefield_with_ligand().createSystem(full_top, **KWARGS)
    e_complex, pos_min = minimised_energy(sys_full, full_pos, platform, label)

    # split the minimised coordinates, no relaxation of the partners
    pos_np = pos_min.value_in_unit(unit.nanometer)
    p_pos = pos_np[:n_prot] * unit.nanometer
    l_pos = pos_np[n_prot:] * unit.nanometer

    sys_prot = app.ForceField(PROTEIN_FF, "implicit/obc2.xml").createSystem(
        prot_topology, **KWARGS)
    e_prot = single_point(sys_prot, p_pos, platform)

    # the ligand needs the GB force as well, otherwise its desolvation penalty
    # is silently dropped from the difference
    ff_lig = app.ForceField("implicit/obc2.xml")
    tgen_lig = SMIRNOFFTemplateGenerator(
        forcefield=SMALL_MOLECULE_FF, molecules=[off])
    ff_lig.registerTemplateGenerator(tgen_lig.generator)
    sys_lig = ff_lig.createSystem(lig_top, **KWARGS)
    e_lig = single_point(sys_lig, l_pos, platform)

    dg = e_complex - e_prot - e_lig
    return dict(label=label, e_complex=e_complex / 4.184,
                e_protein=e_prot / 4.184, e_ligand=e_lig / 4.184,
                dG_kcal=dg / 4.184, natoms=full_top.getNumAtoms())


def main():
    os.makedirs("mmgbsa", exist_ok=True)
    rec = protein_only(RECEPTOR)
    platform = pick_platform()

    # 2B69 has disordered side chains (the N-terminal ARG has 5 atoms of 11, and
    # amber14SB will not template a partial residue). Fill heavy atoms only; no
    # loops are rebuilt, so nothing is invented where the crystal is silent.
    fixer = PDBFixer(filename=rec)
    fixer.findMissingResidues()
    n_missing_res = len(fixer.missingResidues)
    fixer.missingResidues = {}
    fixer.findNonstandardResidues()
    fixer.replaceNonstandardResidues()
    fixer.findMissingAtoms()
    n_fixed = sum(len(v) for v in fixer.missingAtoms.values())
    fixer.addMissingAtoms()

    ff = app.ForceField(*FORCEFIELDS)
    mod = app.Modeller(fixer.topology, fixer.positions)
    n_before = fixer.topology.getNumAtoms()
    mod.addHydrogens(ff)
    prot_top, prot_pos = mod.topology, mod.positions
    print(f"receptor {rec}: {n_before} heavy (+{n_fixed} rebuilt), "
          f"{n_missing_res} missing loops skipped -> {prot_top.getNumAtoms()} atoms with H")
    print(f"platform {platform.getName()}")
    print(f"force fields: {', '.join(FORCEFIELDS)} + {SMALL_MOLECULE_FF}\n")

    poses = sorted(glob.glob(f"{POSES}/*.sdf"))
    if not poses:
        sys.exit(f"no poses in {POSES}; run extract_poses.py first")

    rows = []
    for sdf in poses:
        label = os.path.basename(sdf)[:-4]
        t0 = time.time()
        try:
            r = run_one(label, sdf, prot_top, prot_pos, platform)
            r["ok"] = 1
            print(f"  {label:16s} dG {r['dG_kcal']:8.2f} kcal/mol   "
                  f"({r['natoms']} atoms, {time.time()-t0:.0f}s)", flush=True)
        except Exception as exc:
            r = dict(label=label, ok=0, dG_kcal="", e_complex="", e_protein="",
                     e_ligand="", natoms="")
            print(f"  {label:16s} FAILED: {exc}", flush=True)
            traceback.print_exc()
        rows.append(r)

    good = [r for r in rows if r["ok"]]
    with open(RESULT_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["label", "dG_kcal", "e_complex",
                                           "e_protein", "e_ligand", "natoms", "ok"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v)
                        for k, v in r.items()})

    print(f"\n{len(good)}/{len(rows)} succeeded")
    if good:
        print("\nranked by MM/GBSA (more negative = better):")
        for r in sorted(good, key=lambda x: x["dG_kcal"]):
            print(f"  {r['dG_kcal']:8.2f}  {r['label']}")
    print(f"\nwrote {RESULT_CSV}")
    print("caveat: ligand atoms carry default OBC2 radii and no entropy term is "
          "included, so read the order, not the absolute numbers.")


if __name__ == "__main__":
    main()
