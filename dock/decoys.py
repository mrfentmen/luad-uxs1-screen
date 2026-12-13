"""Does Vina discriminate at all on UXS1? A property-matched decoy test.

Every earlier pass measured whether a candidate beat the true ligand's score.
None of them asked the prior question: given the true ligand and a set of
molecules matched to it in size, polarity and flexibility, does the scoring
function rank the true ligand above them?

If it cannot, no ranking produced by this pipeline means anything, regardless of
how many pockets agree.

Decoys are drawn from the 3,417 approved drugs with SMILES. They are matched to
the active on heavy atoms, H-bond donors, H-bond acceptors, rotatable bonds and
logP, and any molecule with Tanimoto >= 0.4 to the active is removed, so nothing
that resembles the active by chemistry is allowed to act as a decoy.

Reported: where the true ligand ranks among itself plus its decoys.
"""
import csv, os, re, statistics, subprocess, sys, time
from multiprocessing import Pool

from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, Lipinski, rdMolDescriptors
from rdkit.Chem import DataStructs

RDLogger.DisableLog("rdApp.*")

VINA = "./vina"
OUT = "decoy_out"
PAD, FLOOR = 5.0, 16.0

POCKETS = {
    "nad2b69": dict(pdb="2B69.pdb", chain="A", het="NAD", resseq=None,
                    rec="rec.pdbqt", ref="nad.pdbqt"),
    "udp2b69": dict(pdb="2B69.pdb", chain="A", het="UDP", resseq="900",
                    rec="rec.pdbqt", ref="udp.pdbqt"),
}
# strict first, then one relaxed tier if the pool is too small
TIERS = [
    dict(hac=3, hbd=2, hba=3, rot=3, logp=1.5),
    dict(hac=5, hbd=3, hba=4, rot=4, logp=2.5),
]
TARGET = 100


def heavy_atoms_largest(mol):
    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    return max(frags, key=lambda x: x.GetNumHeavyAtoms())


def props(mol):
    return dict(
        hac=mol.GetNumHeavyAtoms(),
        hbd=Lipinski.NumHDonors(mol),
        hba=Lipinski.NumHAcceptors(mol),
        rot=Lipinski.NumRotatableBonds(mol),
        logp=Descriptors.MolLogP(mol),
        fp=rdMolDescriptors.GetMorganFingerprintAsBitVect(mol, 2, 2048),
    )


def load_pool():
    out = []
    for r in csv.DictReader(open("chembl_approved.csv")):
        smi = r.get("smiles")
        if not smi:
            continue
        mol = Chem.MolFromSmiles(smi)
        if mol is None:
            continue
        mol = heavy_atoms_largest(mol)
        p = props(mol)
        p.update(cid=r["chembl_id"], name=r["name"])
        out.append(p)
    return out


def active_props(sdf):
    sup = [m for m in Chem.SDMolSupplier(sdf) if m is not None]
    if not sup:
        sys.exit(f"cannot read {sdf}")
    mol = heavy_atoms_largest(sup[0])
    p = props(mol)
    p["smiles"] = Chem.MolToSmiles(mol)
    return p


def select_decoys(pool, act, tier):
    chosen = []
    for m in pool:
        if m["cid"] == act.get("cid"):
            continue
        if abs(m["hac"] - act["hac"]) > tier["hac"]:
            continue
        if abs(m["hbd"] - act["hbd"]) > tier["hbd"]:
            continue
        if abs(m["hba"] - act["hba"]) > tier["hba"]:
            continue
        if abs(m["rot"] - act["rot"]) > tier["rot"]:
            continue
        if abs(m["logp"] - act["logp"]) > tier["logp"]:
            continue
        sim = DataStructs.TanimotoSimilarity(act["fp"], m["fp"])
        if sim >= 0.4:
            continue
        m = dict(m)
        m["tanimoto"] = sim
        chosen.append(m)
    chosen.sort(key=lambda m: abs(m["hac"] - act["hac"]) + abs(m["logp"] - act["logp"]))
    return chosen[:TARGET], tier


def box(pdb, chain, het, resseq):
    pts = [(float(L[30:38]), float(L[38:46]), float(L[46:54]))
           for L in open(pdb)
           if L[:6] == "HETATM" and L[17:20].strip() == het and L[21] == chain
           and (not resseq or L[22:27].strip() == resseq)]
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    span = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    return c, [max(FLOOR, s + 2 * PAD) for s in span]


def parse_best(path):
    best = None
    if not os.path.exists(path):
        return None
    for line in open(path, errors="ignore"):
        m = re.match(r"REMARK VINA RESULT:\s+(-?\d+\.\d+)", line)
        if m:
            v = float(m.group(1))
            if best is None or v < best:
                best = v
    return best


def dock(args):
    lig_path, tag, pocket, geom = args
    c, b = geom
    out = f"{OUT}/{pocket}_{tag}.pdbqt"
    got = parse_best(out)
    if got is not None:
        return (tag, pocket, got)
    cmd = [VINA, "--receptor", POCKETS[pocket]["rec"], "--ligand", lig_path,
           "--center_x", f"{c[0]:.2f}", "--center_y", f"{c[1]:.2f}",
           "--center_z", f"{c[2]:.2f}",
           "--size_x", f"{b[0]:.2f}", "--size_y", f"{b[1]:.2f}",
           "--size_z", f"{b[2]:.2f}",
           "--exhaustiveness", "8", "--num_modes", "1", "--seed", "42",
           "--cpu", "1", "--max_evals", "50000", "--out", out]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=900)
    except subprocess.TimeoutExpired:
        return (tag, pocket, None)
    return (tag, pocket, parse_best(out))


def main():
    os.makedirs(OUT, exist_ok=True)
    pool = load_pool()
    print(f"decoy pool (approved drugs with SMILES): {len(pool)}", flush=True)

    actives = {}
    for pocket, sdf in (("nad2b69", "nad.sdf"), ("udp2b69", "UDP_ideal.sdf")):
        actives[pocket] = active_props(sdf)
        a = actives[pocket]
        print(f"\n{pocket} active: hac {a['hac']} hbd {a['hbd']} hba {a['hba']} "
              f"rot {a['rot']} logp {a['logp']:.2f}")

    selected = {}
    for pocket, act in actives.items():
        for tier in TIERS:
            dec, used = select_decoys(pool, act, tier)
            print(f"  {pocket}: {len(dec)} decoys at tier {used}")
            if len(dec) >= 25:
                selected[pocket] = (dec, act, used)
                break
        else:
            selected[pocket] = (dec, act, used)

    jobs = []
    geom = {}
    for pocket in selected:
        spec = POCKETS[pocket]
        geom[pocket] = box(spec["pdb"], spec["chain"], spec["het"], spec["resseq"])
        jobs.append((spec["ref"], "ACTIVE", pocket, geom[pocket]))
    # decoys are approved drugs already prepared in lig3/, so reuse those PDBQTs
    for pocket, (dec, act, used) in selected.items():
        for d in dec:
            p = f"lig3/{d['cid']}.pdbqt"
            if os.path.exists(p):
                jobs.append((p, d["cid"], pocket, geom[pocket]))

    print(f"\nruns: {len(jobs)}", flush=True)
    t0 = time.time()
    scores = {}
    with Pool(4) as pool_:
        for i, (tag, pocket, val) in enumerate(pool_.imap_unordered(dock, jobs, chunksize=2), 1):
            scores.setdefault(pocket, {})[tag] = val
            if i % 100 == 0:
                print(f"  {i}/{len(jobs)}  {time.time()-t0:.0f}s", flush=True)

    print("\n=== can the scoring rank the true ligand above its decoys? ===")
    rows = []
    for pocket, (dec, act, used) in selected.items():
        vals = scores.get(pocket, {})
        active_val = vals.get("ACTIVE")
        dec_vals = [(t, v) for t, v in vals.items() if t != "ACTIVE" and v is not None]
        if active_val is None or not dec_vals:
            print(f"{pocket}: not enough data ({len(dec_vals)} decoys scored)")
            continue
        beaten = sum(1 for _, v in dec_vals if v < active_val)
        n = len(dec_vals)
        pct = 100 * (1 - beaten / (n + 1))
        print(f"{pocket}: active {active_val:.2f} | {beaten}/{n} decoys score better "
              f"| active better than {pct:.0f}% of decoys | p = {(beaten+1)/(n+1):.3f}")
        rows.append(dict(pocket=pocket, active=active_val, n_decoys=n,
                         decoys_better=beaten, percentile=pct,
                         p_value=(beaten + 1) / (n + 1),
                         tier_hac=used["hac"], tier_logp=used["logp"]))

    with open("decoy_results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["pocket", "active", "n_decoys",
                                           "decoys_better", "percentile",
                                           "p_value", "tier_hac", "tier_logp"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v)
                        for k, v in r.items()})
    print(f"\nwrote decoy_results.csv ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
