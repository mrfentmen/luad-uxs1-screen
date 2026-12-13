# Virtual screen against UXS1: pass 1, diagnosis, pass 2

Run date: 2026-12-12. Machine: Intel i5-5257U, 4 logical cores.
Every number below came from a run on that machine. Nothing here is estimated.

**Headline correction.** Pass 1 concluded "no credible lead". That conclusion was
wrong, and the reason was a measurement problem, not biology. Pass 2 finds an
enriched set of 25 candidates, 8 of which beat the true ligand's docking score in
all three pockets tested. Details and the exact reason for the reversal are below.

**Where this document ended up.** The paragraph above is now itself superseded,
twice. Passes 4c and 5 showed that the 25 candidates were a product of a box too
small to contain the reference ligand, so "no credible lead" was closer to right
than the reversal was. Pass 7 tested and killed the library explanation. Pass 8
found every ligand sitting correctly in the substrate pocket and showed that the
large MM/GBSA margin is a charge artifact, not an affinity difference.

This file is kept in order because the sequence is the point: each confident
result was wrong in a way the next control exposed. `../PAPER-UXS1-SCREEN.md` is
the version written after the corrections; `../EVIDENCE-AUDIT.md` checks the
target and the literature compound against outside data.

## Why UXS1

`luad-research/RESULTS.md` found UXS1 as the top LUAD-selective dependency
(delta -0.349, q = 1.4e-07). Open Targets reports **0 known drugs and 0 clinical
candidates** for UXS1. It is an undrugged target, so in-silico is the only cheap
first move.

## Structures used

| PDB | resolution | what it is | role here |
|---|---|---|---|
| **2B69** | **1.21 A** | UXS1 wild type, NAD + 2 x UDP | primary receptor, two pockets |
| **4gll** | 2.50 A | UXS1 wild type, NAD | second conformation, same NAD pocket |
| 4lk3 | 2.64 A | UXS1 **R236A** catalytic mutant, NAD + UDP-glucuronic acid | not used as a drug receptor |
| 4m55 | 2.86 A | UXS1 **R236H** catalytic mutant | not used as a drug receptor |

4lk3 and 4m55 are catalytic mutants, which is why they trap the substrate. They
are the only structures with UDP-glucuronic acid bound, but a mutant active site
is a poor model of the wild-type drug site, so they were dropped from the screen.
This is a real limitation of the structural record for this target: **there is no
wild-type UXS1 structure with the substrate bound.**

Receptor prep for 2B69: chain A, waters stripped (353 atoms), 10 MSE -> MET,
alternate locations resolved, NAD and UDP removed. Residues 4, 5, 42, 52, 90,
163, 313, 314 dropped by meeko (incomplete templates). Residue A:90 sits 11.3 A
from the NAD box centre, so the pocket has a small gap.

## Pass 1: what was run and what was wrong

3,118 prepared ligands (from 3,417 ChEMBL `max_phase=4` records carrying a
SMILES), 3,112 docked into the NAD site, exhaustiveness 1, `max_evals 50000`,
~23 min. NAD redocked to 0.38 A with 94% of
atoms within 2 A, so the geometry was fine.

Three defects, all measured afterwards:

**1. The search was too shallow.** 30 molecules sampled across the whole ranking
were redocked at exhaustiveness 8:

```
mean   |exh 1 - exh 8|   0.83 kcal/mol
median |exh 1 - exh 8|   0.54
max    |exh 1 - exh 8|   4.79
seed-to-seed at exh 8    0.14
```

Search noise was 0.83 kcal/mol while the enrichment test in pass 1 looked for a
0.11 kcal/mol difference. The test could never have seen anything. NAD itself
moved from -7.43 to **-10.03** when searched properly.

**2. There was no calibration.** Pass 1 had no idea what a good score looked
like for this target, so "-12 is the best score" meant nothing. The fix was to
measure the true ligand in the same pocket with the same protocol.

**3. There was no control group.** Pass 1 ranked the library but never checked
whether the ranking carried information. The fix was 100 molecules drawn at
random from the rest of the library, scored identically.

One suspicion was tested and **refuted**: the score is not dominated by molecular
size. Fitting score against heavy-atom count over 2,696 molecules gives
`score = -7.019 + 0.0179 * heavy_atoms` with **R^2 = 0.006** and a residual
standard deviation of 1.73 kcal/mol. Size explains essentially none of it.

## Pass 2: calibrated, deeper, three pockets

Candidate set: the 200 best molecules from pass 1 plus 100 random molecules as a
control. Each was docked at **exhaustiveness 8**, `max_evals 50000`, seed 42, into
three pockets:

| pocket | receptor | true ligand | redock score | pose check |
|---|---|---|---|---|
| NAD | 2B69 | NAD | **-10.031** | 0.38 A, 94% within 2 A |
| NAD | 4gll | NAD | **-9.743** | pose in crystal site |
| UDP substrate | 2B69 | UDP | **-9.775** | **0.70 A, 97% within 2 A** |

All three controls reproduce a real crystal pose. These three numbers are the
calibration pass 1 never had.

## Results

**The ranking carries signal.**

```
top group    (n=200)  median vina_best  -9.16
random group (n=100)  median vina_best  -7.23
Mann-Whitney, top better than random:  p = 2.4e-38
```

**The true ligand places where a real binder should.** It is beaten by only a
minority of an approved-drug library:

```
NAD in 2B69   beaten by  29/300  ( 9.7%)   library median -8.83
NAD in 4gll   beaten by  48/200  (24.0%)   library median -8.96
UDP in 2B69   beaten by  32/300  (10.7%)   library median -8.47
```

**The enrichment is strongest at the substrate pocket.** This is the opposite of
pass 1, where the NAD-pocket enrichment test failed at p = 0.57.

```
candidates scoring better than the true ligand at the UDP site:
  top group    14.5%
  random group  3.0%
  Mann-Whitney p = 3.4e-16
```

**The pockets agree with each other, moderately.**

```
2B69 NAD vs 4gll NAD   rho = +0.55   (same pocket, two conformations)
2B69 NAD vs 2B69 UDP   rho = +0.58   (two different pockets)
4gll NAD vs 2B69 UDP   rho = +0.26
```

The 2B69/4gll correlation of 0.55 is the cost of a rigid receptor: one
conformation changes the ranking by a rank correlation of about half.

## Shortlist

Criterion, fixed before looking at which molecules passed: **beat the true
ligand's score in at least two of the three pockets.**

```
cleared 3 of 3 :  8 molecules
cleared 2 of 3 : 25 molecules
from the random control group: 0 of 25
```

Fisher exact, 25/200 top vs 0/100 random: **p = 2.3e-05**.

| molecule | NAD 2B69 | NAD 4gll | UDP 2B69 | pockets | margin | LE |
|---|---|---|---|---|---|---|
| BICTEGRAVIR | -12.14 | -12.43 | -10.65 | 3/3 | +5.67 | -0.38 |
| DROPERIDOL | -10.58 | -10.55 | -10.23 | 3/3 | +1.82 | -0.38 |
| FLIBANSERIN | -10.14 | -10.45 | -10.72 | 3/3 | +1.77 | -0.36 |
| **DABRAFENIB** | -10.21 | -10.10 | -10.98 | 3/3 | +1.74 | -0.29 |
| INDORAMIN | -10.27 | -10.19 | -10.39 | 3/3 | +1.30 | -0.40 |
| NEBIVOLOL | -10.44 | -9.86 | -10.05 | 3/3 | +0.80 | -0.36 |
| SITAGLIPTIN | -10.14 | -10.02 | -9.96 | 3/3 | +0.57 | -0.36 |
| DOMPERIDONE | -10.28 | -9.79 | -9.99 | 3/3 | +0.51 | -0.34 |
| OLAPARIB | -10.29 | -11.09 | -9.71 | 2/3 | +1.54 | |
| KETANSERIN | -9.96 | -10.84 | -10.13 | 2/3 | +1.38 | |
| DOLUTEGRAVIR | -11.45 | -10.06 | -9.31 | 2/3 | +1.27 | |
| LUMACAFTOR | -9.83 | -10.52 | -10.12 | 2/3 | +0.92 | |
| OPICAPONE | -10.25 | -9.49 | -10.61 | 2/3 | +0.81 | |

Full list of 25 in `final_shortlist.csv`.

Two independent scoring functions were run on the NAD site. They agree only
partly: Spearman **rho = 0.39**, the two top-20 lists overlap **8/20**, and the
median scale offset is 3.08 kcal/mol. So this is **not** a consensus result. The
shortlist rests on one scoring function applied to three pockets.

## What this does and does not mean

**Does mean:** the pipeline now separates real signal from noise. Among 100
random approved drugs, 1 scored better than the true ligand's NAD score and none
cleared two pockets. Among the 200 screen candidates, 28 beat that score
(16-fold enrichment, p = 6.7e-05) and 25 cleared two pockets (p = 2.3e-05). That
is a screen that works, which pass 1 did not have.

**Does not mean:** any of these molecules binds UXS1. A docking score is a
pose-quality estimate, not a binding free energy. Bictegravir's +5.67 kcal/mol
margin over the calibration is far outside the spread of everything else and is
exactly what the classic Vina false-positive class looks like: large, flat,
lipophilic, and full of aromatic rings. Ligand efficiency for the triple
clearers is a flat 0.29-0.40, again the signature of greasy molecules winning on
buried surface.

**One circularity, stated plainly:** the 200 candidates were chosen by their
2B69 NAD score, so the 2B69 column of the shortlist is not independent evidence.
Only the 4gll and UDP columns are, and both correlate with the selection score
(0.55 and 0.58), so even those are partly predicted by it. The clean statement is
that a NAD-pocket score generalises to a second conformation and to the substrate
pocket, and the molecules that generalise are the shortlist.

## Limits

1. **Score is not affinity.** No rescoring (MM/GBSA, FEP) was done on the
   shortlist. Vina's own authors do not claim kcal/mol accuracy.
2. **Rigid receptor, no flexible side chains.** `--flex` was not used. A:90 is
   still missing from the pocket.
3. **Two conformations of one protein, both wild type.** Both have NAD bound. No
   apo structure, no substrate-bound wild-type structure exists.
4. **The only substrate-bound structures (4lk3, 4m55) are catalytic mutants** and
   were excluded from the screen.
5. **No explicit waters or ions.** 353 water atoms removed.
6. **Approved drugs only** (3,118 molecules). No novel or virtual chemistry, so
   the best possible answer is "an existing drug might fit".
7. **Salts deduped by InChIKey connectivity**, but protonation states come from
   ChEMBL neutral SMILES. Charge at pH 7.4 is not modelled.
8. **Search noise after the fix is 0.14 kcal/mol** seed-to-seed, small against
   the margins in the table but not zero.

## Files

| file | what |
|---|---|
| `diagnose.py`, `diag_report.txt` | the three measurements that explain pass 1 |
| `diag_size_corrected.csv` | 2,696 molecules with size-corrected scores |
| `rescore.py`, `rescore.csv` | 300 candidates, vina + vinardo at exh 8 |
| `udp_screen.py`, `udp_site_scores.csv` | 300 candidates in the UDP site |
| `ensemble.py`, `gll_scores.csv` | 200 candidates in the 4gll conformation |
| `final_report.py`, `final_shortlist.csv` | calibration, pocket agreement, shortlist |
| `prep_receptor2.py`, `make_ref_lig.py` | receptor and reference-ligand prep |
| `docked/` | 3,112 pass-1 poses |
| `resc/`, `udp_out/`, `gll_out/` | pass-2 poses |

## Reproduce

```bash
cd luad-research/dock
. .venv/bin/activate
python fetch_ligands.py            # ChEMBL approved drugs -> chembl_approved.csv
python make_ligands3.py            # -> lig3/ (3,118 ligands)
./run4.sh                          # pass 1, exhaustiveness 1
python diagnose.py                 # the three measurements
python prep_receptor2.py 4gll.pdb A - rec4gll
mk_prepare_receptor.py --read_pdb rec4gll.pdb -o rec4gll -p rec4gll.pdbqt \
  -x --box_center 48.99 25.34 40.83 --box_size 24 24 24
python rescore.py                  # pass 2, exhaustiveness 8, two scorings
python udp_screen.py               # substrate pocket
python ensemble.py                 # 4gll conformation
python final_report.py             # shortlist
```

Controls:

```bash
./vina --receptor rec.pdbqt --ligand nad.pdbqt --exhaustiveness 8 \
  --center_x 41.79 --center_y 34.96 --center_z 24.85 \
  --size_x 15 --size_y 15 --size_z 15 --out nadctrl/nad_out.pdbqt
./vina --receptor rec.pdbqt --ligand udp.pdbqt --exhaustiveness 8 \
  --center_x 50.48 --center_y 21.14 --center_z 23.36 \
  --size_x 15 --size_y 15 --size_z 15 --out udpctrl/udp_out.pdbqt
```

## What would change the answer

- **Any experimental binding measurement.** Surface plasmon resonance or an
  ITC competition assay against NAD on the top 3 would settle more than another
  thousand simulations.
- **MM/GBSA or FEP rescoring** of the 8 triple-clearers. This is the single
  cheapest next computational step with real information in it.
- **Flexible side chains** (`--flex`) on the residues lining the NAD pocket, to
  test whether the rigid-receptor limitation is what keeps the correlations at
  0.55.
- **A substrate-bound wild-type structure.** None exists. Solving one would
  remove limit 4.

---

# Pass 3: pose quality, a published hit, and the assay that would settle it

## 3a. Do the shortlist molecules hold one pose?

Five random seeds each, exhaustiveness 8. Mean pairwise heavy-atom RMSD between
the five top poses. A real binder reproduces one pose; a false positive lands
somewhere new each time. No superposition is needed, because Vina writes poses in
the receptor frame.

| molecule | NAD 2B69 RMSD | NAD 4gll RMSD | polar share |
|---|---|---|---|
| BICTEGRAVIR | 0.03 A | 0.09 A | 31% |
| DABRAFENIB | 0.06 A | 0.64 A | 38% |
| DOLUTEGRAVIR | 0.03 A | 0.05 A | 36% |
| INDORAMIN | 0.60 A | 0.25 A | 22% |
| FLIBANSERIN | 0.97 A | 0.47 A | 33% |
| DROPERIDOL | 0.75 A | **4.76 A** | 30% |
| OLAPARIB | **2.50 A** | **3.62 A** | 41% |
| KETANSERIN | **4.19 A** | **4.50 A** | 36% |

Polar share = ligand N/O within 3.5 A of protein N/O, as a fraction of all close
contacts. All eight sit at 22-41%, so they win mostly on hydrophobic contact.
That is the classic Vina false-positive signature, and it still applies.

**Three of the eight do not hold a pose**: droperidol, olaparib and ketanserin
move 2.5-4.8 A between seeds. Their scores are not trustworthy and they should
leave the shortlist.

## 3b. Flexible side chains

Six pocket residues were allowed to move (A:35, A:39, A:147, A:151, A:177, A:188)
through meeko `-f`. **The NAD control drops from -10.031 to -7.506**: freeing the
side chains costs the true ligand 2.5 kcal/mol. Against that weaker calibration
7 of the 8 still clear it. Domperidone (-6.99) does not.

## 3c. The published UXS1 hit

A 2026 Advanced Science paper (PMC13336104) reports a virtual screen of 17,676
natural products against UXS1 and names **plantainoside** as the most effective
compound. It is the only external check available on this pipeline, so it was run.

Their protocol, taken from the methods section: Glide SP -> XP -> MM-GBSA, OPLS4
force field, **substrate (UDP-glucuronic acid) site of the 4GLL structure**,
filters XP < -6 kcal/mol and MM-GBSA < -40 kcal/mol, 126 compounds advanced to a
high-content screen. They also state that a compound specifically targeting UXS1
was previously unreported.

Compound used here: **plantainoside D**, CHEMBL452413, CAS 147331-98-4,
C29H36O16, 640.6 g/mol, purchasable (BOC Sciences, 5 mg $939). The paper excerpt
available here does not give the letter, so D is assumed: it is the common
plantainoside and the one with a reference standard.

| test | plantainoside D | true ligand | difference |
|---|---|---|---|
| 2B69 UDP site, 15 A box | -7.96 | UDP -9.78 | 1.82 worse |
| 2B69 UDP site, 18 A box | -9.68 | UDP -9.89 | 0.21 worse |
| 2B69 NAD site, 18 A box | -10.09 | NAD -10.92 | 0.83 worse |
| 4gll substrate site, mapped | -6.98 | UDP -6.20 | site unusable |
| 59-molecule series, UDP 18 A | rank **5/59** | series median -8.19 | top 7% |

The 4gll substrate site could not be used. 4gll has no substrate bound, and once
the 2B69 UDP position is mapped onto it by superposing the shared NAD (0.78 A
over 44 atoms), the pocket scores **NAD better than UDP** (-7.41 vs -6.20). That
site is open in the unliganded structure, so any comparison in 4gll is against an
unformed pocket.

**Verdict on the external check: weakly positive.** Plantainoside D is not ranked
above the true ligand, but it lands within 0.2-0.8 kcal/mol of it, and inside its
own chemical series it ranks 5th of 59. A scoring function that buried the
literature hit in the middle of its own series would be useless. This one does
not.

## 3d. New limit, and a serious one: box size

The same true ligand scores differently depending on the search box:

```
NAD in 2B69, 15 A box   -10.031
NAD in 2B69, 18 A box   -10.921
UDP in 2B69, 15 A box    -9.775
UDP in 2B69, 18 A box    -9.890
```

0.89 kcal/mol from box size alone. Shortlist margins in pass 2 run 0.51 to 1.82
kcal/mol. **A margin of that size is not resolvable.** The ranking is meaningful
in aggregate (Fisher p = 2.3e-05), but an individual margin under 1 kcal/mol
should not be read as evidence on its own.

## 3e. MM/GBSA: blocked, and here is exactly where

The attempt failed at the force-field step, not at the physics:

```
pip install openmm            -> 8.6.1 installs, import fails
                                 "symbol not found in flat namespace
                                  (__ZN6OpenMM10Integrator11setStepSizeEd)"
pip install openmm==8.3.1     -> imports, engine works
pip install openmmforcefields -> No matching distribution for this platform
pip install openff-toolkit    -> ResolutionImpossible on Python 3.13
```

OpenMM itself works. There is no ligand force field available on this
combination (Python 3.13, macOS x86_64). Without GAFF or OpenFF parameters for
the ligand, an MM/GBSA number would be invented rather than computed, so none is
reported. The fix is a conda environment with AmberTools (`antechamber`,
`parmchk2`), or Python 3.12 where openff-toolkit resolves.

## 3f. The assay that would actually settle this

UXS1 activity is measurable and every reagent is purchasable.

**Enzyme assay, from the published protocol.** 50 mM potassium phosphate pH 8.0,
5 mM UDP-glucuronic acid, 0.5 mM NAD+, 0.2 mg/mL enzyme, 25-37 C, quench with 80%
methanol, spin, then HPLC on a C18 column with 40 mM tetrabutylammonium bromide
and 20 mM phosphate pH 5.9, UV 262 nm (Li et al., FEBS Letters 2026). Simpler
variant: 40 mM Tris pH 7.4, 1 mM NAD+, 1 mM UDP-GlcA, 15 min, SAX-HPLC
(PNAS 2001).

**Two built-in positive controls, no compound needed.** The 2001 paper measured
inhibition of this same reaction: UDP at 1 mM leaves 29% activity, NADH at 1 mM
leaves 34%. So the assay can be proven to work using two cheap known inhibitors
before any shortlist molecule is tested.

**Protein.** Full-length human UXS1 is sold: Creative Biolabs MPC3547K (full
length, HEK293, price on request); Boster Bio PROTQ8NBZ7, 20 ug, $1249. Avoid the
Cusabio partial constructs (residues 40-145): that is a fragment, not the
catalytic domain.

**Compound.** Plantainoside D, 5 mg $939 (BOC Sciences). Cell work needs A549 and
PC9 lines. ATCC will not sell to individuals, so that step needs an institution
or a contract lab, which is the one real blocker.

**Cost in time.** One HPLC day with UDP, NADH and two shortlist compounds, once
protein is in hand. That day produces more information about whether any of this
is real than every simulation in this file.

## 3g. What pass 3 changes

- **Remove** droperidol, olaparib and ketanserin from the shortlist. They do not
  hold a pose, so their margins are noise.
- **Dabrafenib remains the strongest candidate**: convergent in both
  conformations (0.06 A, 0.64 A), clears all three pockets rigid, and clears the
  flexible-pocket calibration.
- Bictegravir and dolutegravir are the most pose-stable of all, but both are large
  and greasy with 31-36% polar contacts, so their margins stay suspect.
- The published UXS1 hit is reproduced within 0.2-0.8 kcal/mol, not beaten.
- Margins under 1 kcal/mol sit inside the box-size error and mean nothing alone.

## 3h. Files added in pass 3

| file | what |
|---|---|
| `pose_quality.py`, `pose_quality.csv` | seed convergence and polar/hydrophobic contacts |
| `recflex_rigid.pdbqt`, `recflex_flex.pdbqt` | receptor with 6 flexible pocket residues |
| `flex_out/` | flexible-receptor poses |
| `smiles_to_pdbqt.py` | SMILES to PDBQT, same path as the library |
| `focused_lib.py`, `focused_series.csv` | 59-molecule ChEMBL series around plantainoside D |
| `lig_series/`, `series_out/` | series ligands and poses |
| `ref_out/` | plantainoside D poses |

---

# Pass 4: unblocking MM/GBSA, fixing the box artefact, and the lab brief

## 4a. MM/GBSA: still blocked, but the blocker is now pinned down

Pass 3 stopped at the force field. This pass tried every pip route available on
this machine and found exactly where it dies.

**OpenMM itself.** `openmm==8.6.1` installs on both Python 3.13 and Python 3.12
and then fails to import with the same error:

```
ImportError: dlopen(... openmm/_openmm.cpython-312-darwin.so ...)
  symbol not found in flat namespace (__ZN6OpenMM10Integrator11setStepSizeEd)
```

`openmm==8.3.1` imports and runs on both. So the engine is available, at a pinned
version.

**The force fields.** This is where it stops:

```
uv pip install openmmforcefields
  -> PyPI only offers 0.15.1, which is yanked, so the resolver refuses
uv pip install "openmmforcefields @ git+https://github.com/openmm/openmmforcefields"
  -> works, installs 0.16.0+11.g0edd3bb
uv pip install openff-toolkit            (Python 3.12)
  -> resolution fails on torch / openff-nagl: no macOS x86_64 build
uv pip install openff-toolkit            (Python 3.11)
  -> openff-toolkit >= 0.19 requires Python >= 3.12, older versions unusable
uv pip install openff-toolkit-base
  -> not in the package registry: conda-forge only
```

**Conclusion.** Every component exists except a ligand force field, and that one
is conda-only. There is no honest MM/GBSA number to report from a pip
environment on macOS x86_64 with Python 3.11-3.13.

**The one remaining path, as a single command.** micromamba, no root needed:

```
curl -Ls https://micro.mamba.pm/api/micromamba/osx-64/latest | tar -xvj bin/micromamba
./bin/micromamba create -y -n ff -c conda-forge \
    python=3.11 openmm openmmforcefields openff-toolkit
```

That environment would let `SystemGenerator` build protein with amber14SB and the
ligand with OpenFF, and MM/GBSA becomes a single-trajectory energy difference.
It was not run here because it is a second multi-hundred-megabyte environment for
one number, and the pip evidence above already identifies it as the only route.

## 4b. The lab brief exists as a deliverable

`luad-research/ASSAY-BRIEF.md` is a one-page brief written to be handed to a lab.
It contains the reaction, the HPLC readout, five controls, a plate plan, a
decision tree, and every price read from a supplier page:

| reagent | code | pack | price |
|---|---|---|---|
| human UXS1, full length | Creative Biolabs MPC3547K | quote | on request |
| human UXS1, alternate | Boster Bio PROTQ8NBZ7 | 20 ug | $1249 |
| UDP-glucuronic acid | TargetMol T19595 | 25 mg | $91 |
| UDP-glucuronic acid (cheapest small pack) | Cayman 20674 | 5 mg | $28 |
| beta-NAD sodium salt | Sigma N0632 | 1 g | $85.40 |
| NADH disodium (control inhibitor) | Thermo J61638.03 | 1 g | $69.65 |
| plantainoside D | BOC Sciences B0005-053418 | 5 mg | $939 |

The useful arithmetic from it: UDP-glucuronic acid is the cost driver at about
**$1.18 per well**, NAD is effectively free at $85 per 29,000 wells, and one
20 ug protein vial covers about **80 wells at 50 nM** enzyme. The published
0.2 mg/mL kinetics concentration would consume a whole vial per well; that
concentration must not be copied into a screen.

Two published control inhibitors (UDP leaves 29% activity, NADH leaves 34%) mean
the assay can prove itself working before any shortlist compound is tested.

## 4c. Box-size robustness

See the section below; it was still running when this was written.

## 4c. Box-size robustness: the shortlist does not survive

The same 300 candidates, the same pre-fixed criterion ("beat the true ligand in
at least two pockets"), all three pockets rebuilt with an 18 A box. 903 docking
runs, 1,895 s.

**The calibration itself moves.**

| pocket | 15 A | 18 A | shift |
|---|---|---|---|
| NAD in 2B69 | -10.031 | -10.917 | -0.89 |
| NAD in 4gll | -9.743 | **-11.600** | **-1.86** |
| UDP in 2B69 | -9.775 | -9.890 | -0.12 |

The 4gll pocket is the unstable one: with a larger box it finds a much better NAD
pose, so the bar for a candidate rises by almost 2 kcal/mol.

**The shortlist collapses.**

```
shortlist at 15 A: 25 molecules
shortlist at 18 A:  3 molecules
overlap:            3   (nothing appears at 18 A that was absent at 15 A)
```

| molecule | cleared at 15 A | cleared at 18 A |
|---|---|---|
| BICTEGRAVIR | 3/3 | **3/3** |
| DOLUTEGRAVIR | 2/3 | **2/3** |
| LUMACAFTOR | 2/3 | **2/3** |
| DABRAFENIB | 3/3 | 1/3 |
| DROPERIDOL | 3/3 | 1/3 |
| FLIBANSERIN | 3/3 | 1/3 |
| INDORAMIN | 3/3 | 1/3 |
| NEBIVOLOL | 3/3 | 1/3 |

### Two corrections to earlier passes

**Pass 3 named dabrafenib the strongest candidate and recommended it for the
assay.** That claim is withdrawn. With the box fixed at 18 A it clears 1 of 3
pockets. Its pose convergence was genuinely good, but pose convergence is not the
same as robustness, and I conflated them.

**Passes 2 and 3 quoted Fisher p-values (6.7e-05 and 2.3e-05) as evidence the
shortlist was real.** Those p-values were computed against calibrations measured
at one box size. Since the calibration moves 0.89-1.86 kcal/mol when the box
changes, the p-values describe separation at one arbitrary setting, not a
property of the scoring function. They should not be quoted as evidence that any
molecule binds UXS1.

### What actually survives, and it is very little

Bictegravir clears all three pockets at both box sizes. It is also the largest
and greasiest molecule on the list, with the lowest polar contact share (31%).
That combination is the textbook Vina false positive, so surviving both boxes
does not make it a hit.

**No compound from this work should be called a hit.** The docking result does
not survive a change to one arbitrary protocol parameter, which means the ranking
is not measuring what it was assumed to measure. Only an experiment can settle it.

### What this says about the method, which is the useful part

The pipeline was built carefully in pass 2 (controls redock, calibration, random
control group, enrichment statistics). All of that was real and all of it was
undone by a choice that had been made casually: the size of the search box. The
lesson is that docking sensitivity analysis needs to happen *before* candidate
lists are published, not after, and that a calibration which moves more than the
effect being measured cannot support any per-molecule claim.

---

# Pass 5: the correct box, a decoy test, and MM/GBSA

## 5a. One bug found, and it explains passes 2 and 3

Every earlier screen used a **15 A** cube. The crystal NAD in 2B69 spans
**6.3 x 16.8 x 9.7 A**. The longest axis is 16.8 A, so the reference ligand did
not fit inside its own search box. The bar the candidates were being measured
against had already been handicapped.

That is not a judgement call, it is arithmetic, and it invalidates the 15 A
results on its own.

## 5b. Box derived from the ligand, not from convenience

Rule: centre on the crystal ligand centroid, then size each axis as
`crystal span + 2 x 5 A`. The 5 A padding is the usual allowance for a ligand to
sit a little off the crystallographic pose. Nothing is tuned.

| pocket | ligand atoms | span (A) | derived box (A) | volume (A^3) |
|---|---|---|---|---|
| NAD in 2B69 | 44 | 6.3 x 16.8 x 9.7 | 16.3 x 26.8 x 19.7 | 8,606 |
| NAD in 4gll | 44 | 13.3 x 14.0 x 7.0 | 23.3 x 24.0 x 17.0 | 9,506 |
| UDP in 2B69 | 25 | 9.5 x 6.2 x 6.8 | 19.5 x 16.2 x 16.8 | 5,308 |

## 5c. The hit count is a function of box volume

All 300 candidates, three boxes, same criterion, same seeds.

| box | volume (A^3) | beat NAD 2B69 | beat NAD 4gll | beat UDP | cleared 2 of 3 |
|---|---|---|---|---|---|
| 15 A | 3,375 | 29 | 48 | 32 | **25** |
| 18 A | 5,832 | 8 | 1 | 43 | **3** |
| derived | 5,308-9,506 | **0** | **2** | **60** | **2** |

Calibration drift across the same three boxes:

| pocket | 15 A | 18 A | derived |
|---|---|---|---|
| NAD in 2B69 | -10.031 | -10.917 | **-12.196** |
| NAD in 4gll | -9.743 | -11.600 | -11.596 |
| UDP in 2B69 | -9.775 | -9.890 | -9.765 |

The pattern is not noise. Both NAD pockets become progressively harder to beat as
the box grows, because the true ligand is the thing that benefits most from extra
room. The UDP pocket behaves the other way, because UDP is 25 heavy atoms and was
already inside a 15 A box.

**So there is no neutral box.** The number of survivors is set by how much extra
space the control gets, which is a property of the box, not of binding.

## 5d. A decoy test, which had never been run

Every earlier pass asked whether a candidate beat the true ligand. None asked
whether the scoring can rank the true ligand above molecules matched to it in
size, polarity and flexibility but chemically unrelated.

Decoys were drawn from the same 3,417 approved drugs, matched on heavy atoms,
H-bond donors, acceptors, rotatable bonds and logP, with anything at Tanimoto
>= 0.4 to the active removed.

| pocket | decoys found | decoys scoring better than the true ligand | p |
|---|---|---|---|
| NAD in 2B69 | 3 | 0 | 0.250 |
| UDP in 2B69 | **36** | **0** | **0.027** |

The UDP result is real: the pocket prefers UDP over all 36 property-matched
molecules. Vina is not blind here.

The NAD result is not evidence of anything, because only **3** approved drugs
match NAD's properties closely enough to act as decoys. NAD is an outlier in
approved-drug chemical space, and that is the single most useful fact in this
whole report:

> **the library was wrong for the target.** A 3,417-molecule approved-drug set
> contains 2 molecules within relaxed property tolerance of NAD and 12 of UDP.
> The nucleotide pocket evolved for nucleotides, and the screening library
> contains almost none.

That explains why the survivors looked like large greasy drugs that bury
themselves and make few polar contacts. They were winning a competition that had
nothing to do with the chemistry of the site.

## 5e. What the survivors actually are

At the derived box, 2 of 300 clear two pockets:

| molecule | cleared | margin | NAD 2B69 | NAD 4gll | UDP |
|---|---|---|---|---|---|
| bictegravir | 2/3 | +2.38 | -12.160 | -12.496 | -11.276 |
| olanzapine pamoate | 2/3 | -2.48 | -8.873 | -11.978 | -10.228 |

Nobody clears all three. Bictegravir is the only molecule that has now survived
every box setting tried, and it is an integrase inhibitor with no reason to touch
a UDP-glucuronic acid epimerase.

## 5f. MM/GBSA, finally, after five passes of "blocked"

The blocker was never OpenMM. It was that no ligand force field exists on this
machine through pip. The working path is conda-forge:

```
curl -Ls https://micro.mamba.pm/api/micromamba/osx-64/latest | tar -xvj bin/micromamba
export MAMBA_ROOT_PREFIX=$PWD/mamba-root
./bin/micromamba create -y -n ff -c conda-forge \
    python=3.11 openmm openmmforcefields openff-toolkit ambertools pdbfixer
```

That yields openmm 8.6.1, openff-toolkit 0.18.0, openff-nagl 0.5.5, ambertools
24.8. Three things had to be discovered the hard way and are recorded here so
nobody repeats it:

1. **OpenMM 8.6 removed the `implicitSolvent` argument from `createSystem()`.**
   `implicit/obc2.xml` is now a `<Script>` that finds the NonbondedForce and adds
   the GB force itself. Passing `implicitSolvent=app.OBC2` raises
   `The argument 'implicitSolvent' was specified ... but was never used`.
2. **AM1-BCC charges need AmberTools or openff-nagl.** Without either, every
   ligand dies at `assign_partial_charges`.
3. **2B69 has disordered side chains** (the N-terminal ARG has 5 of 11 atoms), and
   amber14SB refuses to template a partial residue. PDBFixer rebuilds heavy
   atoms only; no loops are invented.

Protocol, single trajectory: complex minimised for 600 steps in OBC2 implicit
solvent, then `E(complex)`, `E(protein)` and `E(ligand)` evaluated at those same
minimised coordinates with no further relaxation. Protein amber14SB, ligand
OpenFF 2.1.0. `dG = E(complex) - E(protein) - E(ligand)`.

| molecule | MM/GBSA dG (kcal/mol) | what it is |
|---|---|---|
| NAD | **-131.69** | the real ligand in the 2B69 NAD site |
| UDP | **-118.91** | the real ligand in the UDP site |
| plantainoside D | **-107.84** | the literature UXS1 inhibitor |
| dabrafenib | -73.64 | top approved-drug candidate |
| bictegravir | -67.42 | the only docking survivor across all boxes |
| dolutegravir | -61.91 | docking survivor at two boxes |
| lumacaftor | failed | AM1-BCC charge assignment refused this molecule |

**This is the first result in five passes that separates the true ligands from
the drugs by a margin larger than the noise.** The worst true ligand (plantainoside
D, -107.84) is 34 kcal/mol ahead of the best approved drug (dabrafenib, -73.64).
Docking differences were of order 1-2 kcal/mol; this gap is an order of magnitude
larger than anything the docking produced.

The ranking is also chemically coherent. Both nucleotide substrates come first.
Plantainoside D, an actual reported UXS1 inhibitor, comes third and ahead of every
synthetic drug. The approved drugs, which include an integrase inhibitor and a
BRAF inhibitor with no business in a sugar-nucleotide pocket, come last in a
tight cluster.

### What this does not say

- No entropy term. Absolute values are inflated; only the order and the spacing
  mean anything.
- Ligand atoms carry default OBC2 radii, because no per-atom GB radii were fitted
  for them.
- The poses were the 15 A ones from pass 2. Rebuilding them at the derived box
  and re-running MM/GBSA would be the cleaner version of this test.

# Pass 6: one site, seven ligands, a comparison that is actually fair

## 6a. The flaw pass 5f left in

Pass 5f produced a clean-looking MM/GBSA table. It was not clean. NAD had been
docked into the NAD site, UDP into the UDP site, and the drugs into the NAD site,
and then all seven numbers were printed side by side. A ligand scored in the
pocket it evolved to occupy is not comparable to a ligand scored in someone
else's pocket.

The fix is simple and was overdue: put all seven in one site, with one receptor,
from one box. The UDP site was chosen because that is the site the assay
measures and the site the literature compound occupies.

`run_two_docks.sh` docked NAD and plantainoside D into the derived-box UDP site
(NAD had never been placed there). `extract_poses.py` gained a second pose set,
`udp_derived`, and `mmgbsa.py` gained an output-name override so the new run
could not overwrite the old table.

## 6b. Docking in the UDP site, at the derived box

| ligand | vina, derived-box UDP site |
|---|---|
| NAD | -11.251 |
| plantainoside D | -10.002 |
| UDP (reference) | -9.765 |

NAD out-scores its own substrate in the substrate site, which is what a larger
nucleotide with more contact area should do. Plantainoside D clears UDP by
0.24 kcal/mol, which is inside the noise of a single docking run.

## 6c. MM/GBSA with everything on the same footing

| ligand | MM/GBSA (kcal/mol) | class |
|---|---:|---|
| UDP | -156.05 | native substrate |
| NAD | -125.61 | native cofactor |
| plantainoside D | -74.49 | literature inhibitor |
| bictegravir | -68.15 | approved drug |
| dabrafenib | -66.85 | approved drug |
| dolutegravir | -55.15 | approved drug |
| lumacaftor | -51.45 | approved drug |

Seven of seven succeeded. Two needed retries: in the batched run the charge
assignment failed for NAD and UDP, and NAD succeeded when re-run alongside UDP,
and UDP succeeded only when run alone. The retry that produced UDP's number ran a
single ligand with nothing competing for memory. That is a reproducibility wart
worth recording: this pipeline is not robust when several large charged ligands
are charged in sequence.

**The gap is the result.** The best approved drug sits 88 kcal/mol behind the
native substrate and 57 kcal/mol behind the native cofactor. Plantainoside D
sits 82 behind UDP and 51 behind NAD. On a method where a few kcal/mol is a
decision, this is not a ranking with a winner near the top. It is two native
ligands and then a long drop.

One caveat that must not be buried: UDP and NAD are native ligands docked into
their own binding sites. Self-docking is the easiest case a scoring function ever
sees and it inflates their numbers. The bias runs in favour of the references
and against the drugs, so the direction of the verdict is safe. The 88 kcal/mol
magnitude is not a physical binding-energy difference and should never be quoted
as one.

# Pass 7: the library hypothesis, tested instead of asserted

## 7a. What pass 5d claimed

Pass 5d found that 3 of 3,417 approved drugs resemble NAD in size and that 36
resemble UDP. It concluded that the library was wrong for the target, and that a
nucleotide-like or natural-product library would give the site something to
bind.

That was a plausible story, and it was untested. A plausible story that shapes
the next experiment is exactly the kind of claim that needs a control.

## 7b. The three arms

Same receptor, same derived box, same vina settings, same seed, same threshold
(UDP at -9.765). Only the molecules differ.

| arm | n | beat UDP | rate | best | median |
|---|---:|---:|---:|---:|---:|
| prefiltered drugs (pass-2 survivors) | 300 | 60 | 20.0% | -12.24 | -8.87 |
| random approved drugs | 787 | 45 | 5.7% | -11.45 | -7.63 |
| ChEMBL natural products | 794 | 38 | 4.8% | -10.97 | -8.16 |

The natural-product set was built deliberately for this pocket: 130 of 794 carry
a six-membered oxygen ring, against 74 of 787 in the random drug sample, and 3 of
3,417 in the original library.

## 7c. The hypothesis is refuted

Random drugs and natural products beat the substrate at the same rate:
z = -0.83, no difference. Replacing the library with one full of glycosides moved
the hit rate by less than a percentage point.

The 20% figure that made the library story look persuasive was not chemistry at
all. It was pre-selection: those 300 molecules had already survived a 15 A
screen, and against a random drug sample the difference is z = -7.13. What looked
like "the right molecules" was "molecules that passed an earlier filter built
with the same scoring function".

Two secondary observations, both weak:

- Inside the sugar-bearing subset the natural products do better, 12/130 (9.2%)
  against 3/74 (4.1%). That is the direction the hypothesis predicted. With 15
events total it is not evidence, only a reason not to declare the chemical idea
dead.
- The natural-product survivors are less greasy (median logP +1.75 against
  +3.81) and the top of the table contains two camptothecin derivatives, which
  are topoisomerase poisons. Frequent hitters keep turning up, which is what
  happens when a scoring function rewards buried surface over complementarity.

## 7d. What pass 7 means for the project

A better-chosen library does not fix this pipeline. Two independent libraries, one
of them tailored to the pocket's chemistry, agree that roughly 5% of anything
beats the substrate at the derived box, and MM/GBSA then puts every one of those
survivors 50 to 90 kcal/mol behind the native ligands.

The honest reading is that vina at this site is ranking size and buried surface,
and that no amount of library curation will turn it into a lead-finding tool for
UXS1. Pass 5d's story was attractive and wrong, and it has now been tested and
replaced.

Files: `np_library.py`, `np_screen.py`, `drug_random.csv`, `library_compare.py`,
`library_compare.txt`, `np_scores.csv`, `drug_random_scores.csv`,
`mmgbsa_udp_site.csv`.

# Pass 8: the site was never the problem

Passes 1 through 7 treated the docking failure as a searching problem. Every
fix was a fix to the search: a bigger box, a corrected box, more exhaustiveness,
a better library. Pass 8 stops trying to fix the search and asks where the poses
actually are.

They are in the right place. All of them.

## 8a. The energy decomposition that could not be believed

`contacts.py` decomposes the ligand-protein interaction energy residue by
residue, using the same force field as the MM/GBSA run, on the poses as docked.
Heavy atoms, 1.0 nm cutoff, plain Coulomb plus Lennard-Jones.

| ligand | vdW (kcal/mol) | Coulomb | sum |
|---|---:|---:|---:|
| bictegravir | -27.74 | -36.78 | -64.52 |
| lumacaftor | +18.37 | -61.75 | -43.38 |
| dolutegravir | +58.94 | -58.01 | +0.93 |
| dabrafenib | +75.04 | -154.88 | -79.84 |

Read the vdW column. A ligand sitting in a protein pocket has a negative van der
Waals term; that is what binding is. Dabrafenib comes out at **+75**
kcal/mol and dolutegravir at **+59**. Nothing can bind with a repulsive contact
term that size, and the claim "dabrafenib is 89 kcal/mol behind UDP" cannot be
reconciled with a pose that is 75 kcal/mol repulsive on this term alone.

The explanation is mechanical. Vina's scoring function softens the repulsive
wall so its search can pass atoms near each other; its best-scoring poses can
therefore hold atoms slightly inside one another. `footprint.py` counts
protein-ligand heavy-atom pairs closer than 3.0 A, well inside a carbon-carbon
van der Waals diameter:

| ligand | pairs under 3.0 A |
|---|---:|
| lumacaftor | 1 |
| dabrafenib | 2 |
| dolutegravir | 3 |
| bictegravir | 4 |
| udp | 8 |
| plantainoside D | 11 |
| nad | 14 |

Every pose carries a few. The MM/GBSA pass never saw them because it minimises
the complex before evaluating anything: 600 steps of local minimisation removed
the overlaps and then scored the relaxed structure.

**So the per-residue decomposition of raw docking poses measures clash, not
fit, and it was abandoned at four of seven ligands.** That is a finding about
the method, not a failure of the run: no amount of decomposition on unrelaxed
coordinates would have been interpretable, and the question it was built to
answer is answered by geometry instead.

## 8b. Geometry: does each ligand occupy the substrate site?

`footprint.py` asks it without a force field: heavy atoms only, contact at
4.5 A, no energies, nothing that a clash can corrupt.

The UDP footprint is 19 residues:

> PRO81, TYR84, GLU120, ARG144, ASN176, GLY187, ARG188, VAL189, ASN192, PHE193,
> THR204, VAL205, TYR206, GLN211, ARG213, ILE247, ALA270, ASP273, ARG277

Three arginines, two phenylalanines, the glycine-rich loop and the aspartate
that reads the uracil. That is a nucleotide site, and it is the site the
dockings were aimed at.

| ligand | contact residues | shared with UDP | % of UDP footprint | Jaccard | buried |
|---|---:|---:|---:|---:|---:|
| plantainoside D | 27 | 19 | 100.0% | 0.70 | 100% |
| UDP | 19 | 19 | 100.0% | 1.00 | 100% |
| dolutegravir | 21 | 18 | 94.7% | 0.82 | 97% |
| NAD | 28 | 18 | 94.7% | 0.62 | 100% |
| dabrafenib | 27 | 16 | 84.2% | 0.53 | 97% |
| bictegravir | 22 | 15 | 78.9% | 0.58 | 100% |
| lumacaftor | 25 | 15 | 78.9% | 0.52 | 100% |

Every ligand is 97 to 100 percent buried, and every ligand reproduces at least
79 percent of the substrate's contact set. Plantainoside D reproduces all of it.
Dolutegravir, an integrase inhibitor that works by chelating magnesium in a
dinucleotide site, recovers 18 of 19 and is the chemically sensible hit of the
set.

This is the result that reframes the project. **The search found the substrate
pocket for every single ligand.**

One caveat, because it limits what the table can carry: all seven poses came from
a box centred on this site, so finding them here is partly circular. What the test
rules out is the specific explanation the MM/GBSA gap invited — that the drugs
were docking to a different patch of surface and being scored as if that were the
pocket. That explanation is dead. What the test does not do is independently
validate the box; pass 5 did that, from the crystal ligand's extents.

## 8c. Which means the 51-88 kcal/mol gap is not an affinity difference

If every ligand is in the same pocket, the MM/GBSA gap between them and UDP has
to be explained by something other than placement. It is explained by charge.

UDP carries two phosphates. At pH 8 it is a dianion, and the footprint above
shows exactly what a dianion buys in this site: salt bridges to ARG144, ARG188,
ARG213 and ARG277, plus the backbone amides of the glycine-rich loop. A neutral
drug cannot collect that term. Single-trajectory MM/GBSA with OBC2 also charges
the ligand for burying its charge, so the method rewards a nucleotide in an
arginine pocket twice.

An 88 kcal/mol margin corresponds to about 10^64 in affinity. UDP's own Km for
UXS1 is in the micromolar range. The number is not a measured difference; it is
the electrostatic term of a dianion, and comparing a dianion to a neutral
molecule with it is a category error.

What this invalidates, precisely:

- **Reading the gap as "the drugs bind 88 kcal/mol worse"** is not supportable.
  Pass 6's table remains correct as a record of what the method computed, and
  its ordering inside the neutral drugs is still meaningful, because those are
  the same charge class. The UDP-to-drug comparison is not.
- **The earlier verdict "no approved drug is a credible UXS1 inhibitor"
  overstated the evidence.** This pipeline produced no evidence for a drug. It
  is not capable of producing evidence against one when the comparison crosses a
  charge difference. Those are different claims and only the first is earned.

What still stands, because each of these is a within-class or geometric
comparison:

- The decoy test. UDP beat 36/36 property-matched neutral decoys, p = 0.027.
  Same charge class, so the electrostatic term cancels.
- The library test. 4.8 percent of natural products and 5.7 percent of random
drugs beat UDP's docking score. Both arms are neutral molecules in competition,
  so the result is unaffected.
- The box-volume effect. 25 survivors at 15 A, 3 at 18 A, 2 at the derived box.
  Purely geometric.
- The pre-selection effect, z = -7.13. Same reasoning.

## 8d. The target evidence, checked

Everything above is about the compound. The other half of the question is
whether UXS1 deserves the work at all, and until now that rested on one paper.
It now rests on DepMap 24Q4.

| statistic | UXS1 in LUAD lines |
|---|---:|
| lines | 53 |
| mean Chronos | -0.633 |
| dependent (<= -0.5) | 29/53 (55%) |
| strongly dependent (<= -1.0) | 11/53 (21%) |
| non-LUAD mean | -0.284 |
| nonessential control mean | -0.015 |
| common-essential control mean | -1.069 |
| rank among 17,787 genes | 1,358 (92.4th percentile) |

The target thesis holds: UXS1 is a moderate, LUAD-enriched dependency. It is
not LUAD-wide, though. Three common lines are effectively insensitive, and A549,
the line the source paper is built on, sits at -0.469, just above the threshold.

## 8e. The inhibitor evidence, checked

The 2026 paper that named plantainoside screened 17,676 compounds by docking,
carried 126 into a cell assay, and picked one by synergy with metformin. It
reports no enzyme assay, no IC50 against recombinant UXS1, and no binding
measurement. Its UGDH-knockout rescue shows the toxicity needs UDPGA flux; it
does not show the compound touches the enzyme.

Plantainoside D also fails the PAINS filter: `catechol_A(92)`, plus Brenk
catechol and Michael acceptor. It is the only ligand in this set that does.

Full argument in `../EVIDENCE-AUDIT.md`; the plate that would settle it is
`../ASSAY-BRIEF.md`.

## 8f. Why there is no free-energy calculation here

Pass 8c says the ranking needs a method that handles charge properly, and the
honest name for that method is alchemical free energy: FEP or absolute binding
free energy in explicit solvent, with the same net charge handled by
annihilating the ligand rather than by comparing charges across a difference.

It is not in this document because it cannot be run on this machine. It needs
`openmmtools` plus a ligand force field with per-atom GB radii; OpenFF's toolkit
requires PyTorch, and there is no macOS x86 build of PyTorch for this platform.
Seven ligands at three replicates each, on four cores, in explicit solvent, is
weeks of wall time, and the charge-annihilation setup that UDP would need is
where such runs usually fail.

So the correct statement is: this is the method that would answer the question,
and this project did not run it. Nothing in pass 8 should be read as a free
energy calculation.

Files: `contacts.py`, `contacts/*.json`, `footprint.py`, `footprint.csv`,
`footprint.txt`, `chem_alerts.py`, `chem_alerts.txt`, `depmap_fetch.sh`,
`depmap_strip.py`, `depmap_audit.py`, `depmap_audit.txt`.

# Pass 9: the biomarker the mechanism predicts

Not a docking pass, but it belongs here because it is the same question — is the
thing we assumed real? — asked about the target instead of the compounds.

DepMap gives expression and dependency for the same lines, so the paper's flux
model can be tested directly: if UGDH makes the UDPGA that makes UXS1 necessary,
then UGDH expression should predict UXS1 dependency.

| lines | expression | rho versus UXS1 dependency | permutation p |
|---|---|---:|---:|
| LUAD (n = 51) | **UGDH** | **-0.591** | < 0.0001 |
| LUAD (n = 51) | UXS1 | +0.057 | 0.69 |
| LUAD (n = 51) | UGP2 | -0.012 | 0.93 |
| all lines (n = 1,103) | UGDH | -0.258 | < 0.0001 |

UGDH tertiles in LUAD: low -0.388, high -0.977, difference -0.589.

Two of those rows are controls that matter more than the hit. UXS1's own
expression carries no information about UXS1 dependency, which rules out the
"highly expressed genes score as essential" artefact. UGP2, the step directly
upstream of UGDH, also carries none, which rules out general pathway activity.
The signal is the UDPGA-generating step, as the mechanism requires.

Expression is not flux and this is not p-UGDH(S476). But the downstream
prediction was made in advance, is large, and survived its controls.

Pass 9 suggested the project's missing piece was cohort validation of a
UGDH-high group rather than another compound. Pass 9b ran that validation and it
failed, so the missing piece is now a stratified cell experiment — knockdown in
UGDH-high versus UGDH-low lines — which needs a lab, not a docking machine.

### 9b. The two checks that had to follow

**Specificity.** A random 600-gene panel, scored identically against UGDH
expression: distribution mean rho -0.000, sd 0.158 in LUAD lines. UXS1 at -0.591
sits beyond the 1st percentile, and **no other gene in the panel (1 of 593, and
that one is UXS1) reaches it.** The correlation is specific and not a marker of
generalised dependence.

**Translation to patients.** TCGA LUAD PanCancer Atlas via cBioPortal, 497
patients, 180 deaths:

| comparison | n | result | p |
|---|---:|---|---:|
| UGDH high vs low, log-rank | 248 vs 249 | median OS 49.3 vs 49.3 months | 0.97 |
| UXS1 high vs low, log-rank | 248 vs 249 | median OS 49.1 vs 52.6 months | 0.61 |
| UGDH high, Cox adjusted | 485 (177 deaths) | HR 0.90 (0.67-1.23) | 0.52 |
| log2 UGDH per doubling, adjusted | 485 | HR 1.07 (0.96-1.20) | 0.23 |
| high UGDH and low UXS1 vs rest | 123 vs 374 | median OS 47.8 vs 49.3 months | 0.18 |
| stage III/IV, adjusted | 485 | HR 2.56 (1.86-3.51) | < 0.0001 |

The stage row is the positive control and it behaves: chi2 40.4, p 2e-10. The
Cox fit is Newton-Raphson on the Breslow partial likelihood — an earlier BFGS
version reported "not converged" while emitting plausible numbers, which is not
a result and was replaced.

With 177 events the UGDH interval excludes any HR above 1.23, so this is a negative
with adequate power, not a null from an underpowered test.

**So the biomarker is real in cell lines and absent in patients.** Dependency and
prognosis are different claims and both were tested.

### 9c. Protein level, and the one claim that cannot be checked

Pass 9b used mRNA. The paper measured protein, so CPTAC LUAD (Cell 2020,
110 tumours with mass-spec proteomics) is the closer test.

| comparison | n | rho | p |
|---|---:|---:|---:|
| UGDH protein vs UXS1 protein | 110 | **+0.074** | 0.44 |
| UGDH mRNA vs UXS1 mRNA, same samples | 110 | +0.017 | 0.86 |
| UGDH mRNA vs UGDH protein, sanity check | 110 | **+0.881** | < 0.0001 |
| UGDH protein, stage I/II vs III/IV | 63 vs 13 | medians -0.451 vs -0.915 | 0.54 |

The sanity check is the important row: mRNA and protein for the same gene agree
at 0.881, so the data are sound and the null is real rather than noisy. UGDH and
UXS1 do not co-vary at either level in tumours.

**Then pass 9d measured the site anyway.** The claim that cBioPortal's phospho
profile was not addressable was wrong: `/generic-assay-meta/<profile>` lists every
entity, and UGDH has three (T49, T91, S476). The correct data path is
`/generic-assay-data/<profile>/generic-assay/<stableId>`, with hyphens and no
`/fetch`. Recorded because it cost an hour.

| comparison | n | rho | p |
|---|---:|---:|---:|
| p-S476 vs total UGDH protein | 110 | +0.553 | 3.8e-10 |
| p-S476 vs UXS1 protein | 110 | -0.031 | 0.75 |
| p-S476 / total UGDH vs UXS1 protein | 110 | +0.205 | 0.032 |
| p-S476 by stage, III/IV vs I/II | 63 vs 13 | medians +0.069 vs -0.370 | 0.90 |

The site is partly an abundance readout, so it must be normalised. Normalised it
is +0.205 nominal, 0.096 Bonferroni. Right direction, too weak to count.

**The metformin claim cannot be checked with public data.** PRISM is behind a bot
check on the DepMap portal; metformin is not in GDSC's 621 oncology compounds;
and PRISM is single-agent at micromolar while metformin needs millimolar. The
experiment that settles it is the paper's own, and it needs cells.

Files: `depmap_expr.py`, `depmap_biomarker.py`, `depmap_null.py`,
`depmap_null_audit.py`, `tcga_fetch.py`, `tcga_survival.py`,
`cptac_protein.py`, `cptac_phospho.py`, `depmap/expr_subset.csv`,
`depmap/null_matrix.csv`,
`depmap_biomarker.txt`, `depmap_null_audit.txt`, `tcga_survival.txt`,
`cptac_protein.txt`.

## Final verdict

Nine passes, and the answer is still not a drug — but the reason is not the one
earlier passes gave.

What is now established:

1. **The 15 A box was too small to contain NAD.** The reference ligand spans
   16.8 A on its long axis. Everything measured against it in passes 2 and 3 was
   measured against a handicapped control.
2. **The number of survivors is a function of box volume**, dropping 25 to 3 to 2
   as the box grows. No box is neutral, so no candidate count from this pipeline
   can be read as evidence of binding.
3. ~~**The library was wrong for the target.**~~ **Retracted in pass 7.** A
   natural-product library built for this pocket performed no better than random
   approved drugs (4.8% versus 5.7%, z = -0.83). The enrichment that suggested a
   library problem was pre-selection, not chemistry (20% versus 5.7%, z = -7.13).
4. **The MM/GBSA margin between the native ligands and the drugs is a charge
   artifact**, not an affinity difference. All seven ligands sit in the same
   pocket (pass 8b), so the 51-88 kcal/mol gap has to come from the scoring
   function, and it comes from UDP's two phosphates and four arginine salt
   bridges. Ordering within a charge class is meaningful. Ordering across one is
   not.
5. ~~**No approved drug in this set is a credible UXS1 inhibitor.**~~ **Narrowed
   in pass 8.** The best docking score among 300 drugs is -12.24 and the best
   drug trails UDP by 88 kcal/mol, but pass 8a-8c shows both of those numbers
   are charge-contaminated. The defensible claim is narrower and still useful:
   **this pipeline produced no evidence for a drug, and it is not capable of
   producing evidence against one.** What it can say is that no drug did anything
   that a neutral molecule of the same size would not also have done.

6. **The target deserves the work, and has a cell-line biomarker but no clinical
   one.** DepMap puts UXS1 at the 92.4th percentile of essentiality in LUAD lines,
   55 percent of which cross the dependency threshold against a nonessential
   control mean of -0.015. Pass 9 adds UGDH expression predicting UXS1 dependency
   at rho = -0.591, and a 593-gene null panel confirms nothing else comes close.

   But pass 9b tested the patient side and it failed. In TCGA LUAD, UGDH-high
   gives HR 0.90 (0.67-1.23, p 0.52) adjusted for stage, with 177 events — power
   to exclude any HR above 1.23. Stage, the positive control, gives HR 2.56 and
   chi2 40.4. The paper's "high UGDH / low UXS1" group is p 0.18.

   Dependency is not prognosis. Keep the two apart.

7. **The published inhibitor does not stand on its own.** The 2026 paper's
funnel was docking into 126 compounds followed by a cell assay; no enzyme rate
was ever measured. Plantainoside D is additionally the only ligand here that
trips PAINS. It is a literature claim to test, not a lead.

The one compound still worth a plate is **plantainoside D**, and it is worth a
plate because the claim exists in the literature and nobody has checked it
against the enzyme — not because anything in this work supports it.

If this were to continue, the right move is not more docking and not another
library. Pass 7 tested the library idea and it failed; pass 8 tested the box and
the site and found both correct; pass 8c explains why no further rescoring will
help. Three rescoring passes, a decoy set, two libraries and a geometric audit
have converged on the same place: **the search works and the scoring cannot
rank.**

Three things could move it, and none is a docking run:

- **The enzyme assay** in `ASSAY-BRIEF.md`. One plate, one enzyme, $298 of
  compound, and it answers the only question that has been open since the start.
- **An alchemical free energy calculation** with explicit solvent and proper
  charge handling, which this machine cannot run, which pass 8f describes, and
  which `../FEP-PLAN.md` costs at about $400 for a screening-grade answer.
- **Nothing further on the biomarker, for now.** That was checked in pass 9b and
  it did not translate: the dependency correlation is specific, the survival
  effect is absent. What remains on the target side is a proper dependency
  stratification — run UXS1 knockdown in UGDH-high versus UGDH-low LUAD lines and
  measure viability — which the paper in effect did and which this project cannot
  do without cells.

Everything else this pipeline could produce, it has produced.
