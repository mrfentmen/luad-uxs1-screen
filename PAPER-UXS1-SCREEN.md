# What a virtual screen of UXS1 actually measured: box volume, pre-selection, and a charge artifact

> **Superseded by `MANUSCRIPT.md`**, which covers the same ground in the standard
> paper structure and adds the CPTAC protein check and the metformin
> feasibility result. This file is kept as the longer, more narrative version.

A self-contained account of seven docking campaigns against human
UDP-glucuronate decarboxylase (UXS1, UniProt Q8NBZ7) in lung adenocarcinoma, and
of the three independent checks that dismantled the result.

---

## Abstract

UXS1 converts UDP-glucuronic acid to UDP-xylose and is reported to be required in
LUAD lines, making it an attractive undrugged target. We screened 3,417 approved
drugs against its substrate site, then re-screened survivors at three successive
box definitions, added an MM/GBSA rescoring pass, ran a property-matched decoy
test, and finally screened a natural-product library constructed for the pocket's
chemistry.

The screen produced candidates at every stage. None survived contact with a
control. The number of survivors was a function of box volume (25, 3, 2 as the box
grew), and the original box could not physically contain the reference ligand it
was being scored against. The apparent enrichment from library chemistry
disappeared when a random drug sample was compared to a natural-product sample at
the same box (5.7% versus 4.8%, z = -0.83); the 20% enrichment previously observed
was pre-selection (z = -7.13). On a consistent single-site MM/GBSA rescoring, the
best approved drug sits 88 kcal/mol behind the native substrate.

That last number was then checked rather than quoted. A geometric audit shows
every ligand in the set sitting inside the substrate pocket, 97 to 100 percent
buried, reproducing 79 to 100 percent of the substrate's 19 contact residues. The
search worked. The 88 kcal/mol is therefore not a placement effect but an
electrostatic one: the substrate is a dianion with four arginine salt bridges in
that pocket, and the scoring function charges it for that twice. Reported gaps of
this kind across a charge difference are not affinity differences. The target
itself survives an independent check against DepMap: UXS1 is the 1,358th most
essential of 17,787 genes in LUAD lines, with 55 percent crossing the dependency
threshold. The paper's flux mechanism also predicts a biomarker, and that
prediction holds: UGDH expression tracks UXS1 dependency at rho = -0.591 in LUAD
lines, while UXS1's own expression predicts nothing and so does UGP2. The target
is real, has a cell-line dependency biomarker that does not translate into a
survival difference in patients, and still has no compound.

We report this because the failure modes are ordinary and each one produced a
confident-looking result. The pipeline is released with the controls that exposed
it.

---

## 1. Why UXS1

UXS1 (UDP-glucuronate decarboxylase 1) catalyses the decarboxylation of
UDP-glucuronic acid to UDP-xylose, feeding glycosaminoglycan and proteoglycan
biosynthesis. Knockdown is reported to impair viability in LUAD models while
sparing several normal lines. No small-molecule inhibitor of the human enzyme is
in clinical use, and the approved-drug space contains nothing designed against it.

The appeal is obvious: a metabolic enzyme, a defined substrate site, an
undrugged target, and a disease with a poor five-year survival. The appeal is also
the trap, because a nucleotide site accepts many things loosely and rewards large
greasy molecules.

Structure: 2B69 (NAD-bound) and 4GLL (substrate-bound). The catalytic mutants 4LK3
and 4M55 were considered and dropped, since a mutated active site cannot score
wild-type ligands. The 2B69 NAD site and the 4GLL substrate site were both used
early; 2B69's UDP site became the primary model after 4GLL's pocket was found
open and unformed in the deposited coordinates.

---

## 2. Pass 1: is the signal real?

Before trusting any ranking, we measured the noise floor.

- Search noise: the same library docked at exhaustiveness 1 versus exhaustiveness 8
  moved a compound's score by a mean of 0.83 kcal/mol.
- Seed noise at exhaustiveness 8: 0.14 kcal/mol between seeds.
- Raising exhaustiveness helped in 26 of 30 cases, so the extra search was doing
  something.
- A size-bias hypothesis (that larger ligands simply score better here) was tested:
  R-squared = 0.006. Rejected. This mattered later, because the survivors turned
  out to be large anyway, for a different reason.

Conclusion: 0.8 kcal/mol is the resolution of this pipeline. Any shortlist
separated by less than that is noise. Most published shortlists are.

---

## 3. Passes 2 and 3: the screen, and its first artefact

3,417 approved drugs were docked into the 2B69 NAD site and the 2B69 UDP site.
Survivors were rescored, pose quality was inspected, and a 25-compound shortlist
was carried forward.

Two problems surfaced on inspection:

1. **The survivors were large, greasy, and short on polar contacts.** In a site
   built for a nucleotide, the winners were the molecules with the most buried
   carbon.
2. **The shortlist shrank drastically when the search box grew.** A 15 A box gave
   25 survivors; an 18 A box gave 3.

The second observation is diagnostic, and it took two more passes to explain.

---

## 4. Pass 4: MM/GBSA, and a broken box

Getting MM/GBSA running was its own project. OpenMM 8.6.1 is broken on the
available Python versions (a flat-namespace symbol failure in the integrator);
8.3.1 works. `openmmforcefields` is yanked from PyPI and needed a git install.
`openff-toolkit` needs a macOS x86 build of torch that does not exist;
`openff-toolkit-base` is conda-only. The working combination is a micromamba
environment: OpenMM 8.6.1, OpenFF Toolkit 0.18.0, openff-nagl 0.5.5, AmberTools
24.8, PDBFixer 1.12.

Two implementation notes worth recording, because both cost hours:

- OpenMM 8.6 removed the `implicitSolvent` argument from `createSystem()`. The GB
  model is now a `<Script>` in `implicit/obc2.xml` that adds the force itself.
  Passing the old argument raises an error about an unused argument.
- 2B69 has disordered side chains, including an N-terminal arginine with 5 of 11
  atoms. `amber14SB` will not template a partial residue, so PDBFixer's
  `addMissingAtoms` must be called with `missingResidues = {}`.
- `SystemGenerator` is unusable for this system. The working path is
  `SMIRNOFFTemplateGenerator(forcefield=..., molecules=[...])` registered on the
  force field.

MM/GBSA then worked, and its first result was damning: NAD at -131.7, UDP at
-118.9, the best drug at -73.6.

---

## 5. Pass 5: the box was the experiment

The 15 A box could not contain NAD. NAD spans 16.8 A on its long axis.

Every score from passes 2 and 3 had been measured against a reference ligand whose
own binding mode did not fit inside the search space. The control was handicapped.

Boxes were therefore derived from the crystal ligand envelope rather than chosen:

| site | NAD or UDP envelope (A) | derived box (A) | volume (A^3) |
|---|---|---|---|
| 2B69 NAD | 6.3 x 16.8 x 9.7 | 16.3 x 26.8 x 19.7 | 8,606 |
| 4GLL NAD | 13.3 x 14.0 x 7.0 | 23.3 x 24.0 x 17.0 | 9,506 |
| 2B69 UDP | 9.5 x 6.2 x 6.8 | 19.5 x 16.2 x 16.8 | 5,308 |

Re-running at 18 A and at the derived box gave 3 and then 2 survivors from the
same 300 compounds. **The hit count tracked box volume.** No box is neutral, so no
candidate count from this pipeline can be read as evidence of binding.

A decoy test was then run: 36 property-matched decoys designed to resemble UDP in
size, logP, and hydrogen-bond count. UDP beat 36 of 36, p = 0.027. The scoring
function could distinguish the substrate from its decoys, which meant the
library, not the scoring function, was the next suspect.

That suspicion was wrong, and Section 7 shows it.

---

## 6. Pass 6: one site, seven ligands

Pass 5's MM/GBSA table was not a comparison. NAD was scored in the NAD site, UDP in
the UDP site, and the drugs in the NAD site, and the numbers were printed in one
column.

All seven were re-docked into the UDP site at the derived box, poses extracted
through meeko, and rescored with one receptor:

| ligand | MM/GBSA (kcal/mol) | behind UDP | behind NAD |
|---|---:|---:|---:|
| UDP | -156.05 | - | - |
| NAD | -125.61 | 30.4 | - |
| plantainoside D | -74.49 | 81.6 | 51.1 |
| bictegravir | -68.15 | 87.9 | 57.5 |
| dabrafenib | -66.85 | 89.2 | 58.8 |
| dolutegravir | -55.15 | 100.9 | 70.5 |
| lumacaftor | -51.45 | 104.6 | 74.2 |

Docking in that same site put NAD at -11.251, plantainoside D at -10.002 and UDP
at -9.765. NAD out-scores the substrate on docking and loses to it on MM/GBSA,
which is what the difference between buried surface and electrostatics looks
like.

The gap is the result: 88 kcal/mol between the native substrate and the best
approved drug. On a method where 2 kcal/mol decides a case, this is not a ranking
with a winner near the top.

**Caveat stated plainly.** UDP and NAD are native ligands docked into their own
binding sites. Self-docking is the easiest case a scoring function encounters and
it inflates the reference numbers. The bias favours the references, so the verdict
direction is safe, but 88 kcal/mol is a ranking margin and not a thermodynamic
difference. It should never be quoted as a binding-energy gap.

Reproducibility note: in the batched run, AM1-BCC charge assignment failed for NAD
and for UDP. Both succeeded on individual re-runs. The pipeline is not robust when
several large charged ligands are charged in sequence, and the failure is silent
unless it is watched for.

---

## 7. Pass 7: testing the library story

Pass 5's decoy result suggested the library was wrong for the target: of 3,417
approved drugs, 3 resemble NAD in size and 36 resemble UDP, so a nucleotide pocket
had almost nothing to select from. A natural-product library should therefore do
better.

It was built and tested rather than assumed:

- 794 ChEMBL natural products, 130 carrying a six-membered oxygen ring.
- A random sample of 787 approved drugs, excluding the 300 already screened.
- The original 300 pre-filtered drugs, retained as the reference arm.

Same receptor, same derived box, same Vina settings, same seed, same threshold
(UDP at -9.765):

| arm | n | beat UDP | rate | best | median |
|---|---:|---:|---:|---:|---:|
| pre-filtered drugs | 300 | 60 | 20.0% | -12.24 | -8.87 |
| random drugs | 787 | 45 | 5.7% | -11.45 | -7.63 |
| natural products | 794 | 38 | 4.8% | -10.97 | -8.16 |

Random drugs and natural products are indistinguishable: z = -0.83.

The 20% was not chemistry. It was pre-selection: those 300 had already survived a
15 A screen scored by the same function. Against a random drug sample, z = -7.13.

Two secondary observations, both too weak to lean on:

- Within the sugar-bearing subset, natural products lead 12/130 (9.2%) to 3/74
  (4.1%). The predicted direction, on 15 events. Not evidence.
- Natural-product survivors are less greasy (median logP +1.75 versus +3.81), and
  the top of the table contains two camptothecin derivatives, which are
  topoisomerase poisons. Frequent hitters keep appearing wherever a scoring
  function rewards buried surface over complementarity.

---

## 8. Pass 8: testing the verdict itself

The first seven passes all treated the failure as a searching problem, and every
fix was a fix to the search. Pass 8 stops fixing the search and asks a narrower
question: where are the poses?

### 8a. Geometry, because energies could not be trusted

A per-residue decomposition of the poses as docked produced van der Waals terms
of **+75 kcal/mol** for dabrafenib and **+59** for dolutegravir. A bound ligand
cannot have a repulsive contact term of that size. The cause is mechanical: vina
softens the repulsive wall, so its top-ranked poses can hold atoms slightly
inside one another, and the MM/GBSA pass had minimised them away before scoring.
Counting protein-ligand heavy-atom pairs closer than 3.0 A found 1 to 14 per
pose, in every ligand including UDP itself.

So energy decomposition on raw docking coordinates measures clash, not fit. It
was abandoned at four of seven ligands, and the question was answered with
geometry instead.

### 8b. Every ligand is in the substrate site

Heavy atoms only, contact at 4.5 A, no force field, nothing a clash can corrupt.
The UDP footprint is 19 residues: PRO81, TYR84, GLU120, ARG144, ASN176, GLY187,
ARG188, VAL189, ASN192, PHE193, THR204, VAL205, TYR206, GLN211, ARG213, ILE247,
ALA270, ASP273, ARG277.

| ligand | contact residues | shared with UDP | % of footprint | buried |
|---|---:|---:|---:|---:|
| plantainoside D | 27 | 19 | 100.0% | 100% |
| UDP | 19 | 19 | 100.0% | 100% |
| dolutegravir | 21 | 18 | 94.7% | 97% |
| NAD | 28 | 18 | 94.7% | 100% |
| dabrafenib | 27 | 16 | 84.2% | 97% |
| bictegravir | 22 | 15 | 78.9% | 100% |
| lumacaftor | 25 | 15 | 78.9% | 100% |

The search found the pocket for every ligand. One caveat limits this: all seven
poses came from a box centred here, so the test is partly circular. It kills the
explanation the MM/GBSA gap invited — that the drugs were binding a different
patch of surface — and it does not independently validate the box. Pass 5 did
that, from the crystal ligand's extents; the choice of 2B69's UDP site over 4GLL
was made on pocket formation and holds up.

### 8c. The 88 kcal/mol is a charge artifact

If every ligand is in the same pocket, the gap has to come from the scoring
function, and it does. UDP is a dianion making salt bridges to ARG144, ARG188,
ARG213 and ARG277. A neutral drug cannot collect that term, and single-trajectory
MM/GBSA with OBC2 penalises burying charge on top of it. An 88 kcal/mol margin is
about 10^64 in affinity; UDP's Km is micromolar. The number is the electrostatics
of a dianion, and comparing a dianion to a neutral molecule with it is a category
error.

This narrows the earlier verdict. **The pipeline produced no evidence for a drug;
it is not capable of producing evidence against one** when the comparison crosses
a charge difference. What survives is everything that compared like with like:
the decoy result (UDP versus 36 neutral decoys, 36/36, p = 0.027), the library
result (4.8% versus 5.7%), the pre-selection effect (z = -7.13), and the box-volume
effect. All four are within-class or geometric, and none is touched by 8c.

### 8d. The target, checked independently

DepMap 24Q4, Chronos, 53 LUAD lines:

| statistic | value |
|---|---:|
| mean gene effect | -0.633 |
| dependent (<= -0.5) | 29/53 (55%) |
| strongly dependent (<= -1.0) | 11/53 (21%) |
| non-LUAD mean | -0.284 |
| nonessential control mean | -0.015 |
| rank of 17,787 genes | 1,358 (92.4th percentile) |

The target thesis survives. The dependency is not LUAD-wide, though: HCC-827 is
-0.089 and NCI-H1975 is -0.147, and A549, the line the source paper is built on,
sits at -0.469, just above the threshold. "Required in LUAD" is properly
"required in a substantial subset of LUAD".

### 8d-2. The biomarker the mechanism predicts

The paper's model is a flux argument: UGDH makes UDPGA, high UGDH means high
UDPGA, and a cell with high UDPGA cannot survive losing UXS1. That predicts that
UGDH expression should track UXS1 dependency in public data. It does.

| lines | expression | Spearman rho versus UXS1 dependency | p |
|---|---|---:|---:|
| LUAD (n = 51) | UGDH | **-0.591** | < 0.0001 |
| LUAD (n = 51) | UXS1 | +0.057 | 0.69 |
| LUAD (n = 51) | UGP2 | -0.012 | 0.93 |
| all (n = 1,103) | UGDH | -0.258 | < 0.0001 |

UGDH tertiles: -0.388 (low) versus -0.977 (high).

The two null rows are the point. UXS1's own expression predicts nothing about
UXS1 dependency, so this is not the well-known expression-essentiality artefact.
UGP2, one step upstream of UGDH, also predicts nothing, so the signal is the
UDPGA-generating step specifically and not general pathway activity. Expression
is not flux and this is not the paper's p-UGDH(S476) measurement, but the
downstream prediction is confirmed and it was not obvious in advance.

This turns "UXS1 is a LUAD dependency" into "UXS1 is a dependency in UGDH-high
LUAD".

### 8d-3. Two checks on the biomarker, one pass and one fail

**Is the correlation specific?** A random 600-gene panel was scored the same way
to see whether UGDH expression predicts dependency on everything.

| | LUAD lines | all lines |
|---|---:|---:|
| genes scored | 593 | 593 |
| mean rho across genes | -0.000 | +0.005 |
| sd | 0.158 | 0.054 |
| **UXS1** | **-0.591** | **-0.258** |
| genes as extreme as UXS1 | 1 of 593 | 1 of 593 |

That one gene is UXS1. No other gene in the panel reaches it. Pass.

**Does it hold in patients?** TCGA LUAD (cBioPortal public API, 497 patients,
180 deaths), median split and a Cox model adjusted for age, sex and stage.

| comparison | n | result | p |
|---|---:|---|---:|
| UGDH high vs low, log-rank | 248 vs 249 | median OS 49.3 vs 49.3 months | 0.97 |
| UGDH high, Cox adjusted | 485 | HR 0.90 (0.67-1.23) | 0.52 |
| log2 UGDH per doubling, adjusted | 485 | HR 1.07 (0.96-1.20) | 0.23 |
| high UGDH and low UXS1 vs rest | 123 vs 374 | median OS 47.8 vs 49.3 months | 0.18 |
| stage III/IV, adjusted | 485 | HR 2.56 (1.86-3.51) | < 0.0001 |

The stage row is the positive control: the same code finds the effect it should
find. With 177 events the interval excludes any hazard ratio above 1.23, so this
is a real negative rather than a failure to detect. The paper's prognostic claim
does not reproduce here.

UGDH and UXS1 transcripts are also uncorrelated across these tumours
(Spearman -0.002), which neither supports nor refutes a model built on
phospho-protein measurement, but is worth recording.

So the target has a cell-line biomarker and no clinical one. Those are different
claims and the data are clear enough to keep them apart.

### 8d-4. Protein instead of mRNA

The fair objection to 8d-3 is that the paper measured phospho-protein, not
transcript. CPTAC LUAD (Cell 2020) has mass-spec protein for the same tumours:

| comparison | n | rho | p |
|---|---:|---:|---:|
| UGDH protein vs UXS1 protein | 110 | **+0.074** | 0.44 |
| UGDH mRNA vs UXS1 mRNA, same samples | 110 | +0.017 | 0.86 |
| UGDH mRNA vs UGDH protein, data sanity check | 110 | **+0.881** | < 0.0001 |

mRNA and protein agree at 0.881 for the same gene, so the measurements are
good. In that data UGDH and UXS1 do not co-vary at either level.

The site itself turned out to be accessible after all (cBioPortal exposes
per-site ids), and measuring it changes little:

| comparison | n | rho | p |
|---|---:|---:|---:|
| p-S476 vs total UGDH protein | 110 | +0.553 | 3.8e-10 |
| p-S476 vs UXS1 protein | 110 | -0.031 | 0.75 |
| p-S476 / total UGDH vs UXS1 protein | 110 | +0.205 | 0.032 |

The site is partly an abundance readout, so it has to be normalised; normalised,
the relation to UXS1 is +0.205 nominal, 0.096 corrected. Right direction, too
weak to count as support.

### 8d-5. Why the metformin claim is not testable here

The paper's headline is a combination: UXS1 loss plus metformin synergy. Three
reasons that cannot be checked with public data.

1. DepMap's PRISM files are behind a bot check; the index is readable, the data
   are not.
2. Metformin is absent from GDSC's 621-compound oncology list.
3. Even with PRISM, it would not answer: PRISM is single-agent at low micromolar,
   while metformin's metabolic effects need 0.1 to 10 mM.

The experiment that settles it is the one the paper already ran, and it needs
cells.

### 8e. The literature inhibitor, checked

The 2026 paper that named plantainoside screened 17,676 compounds by docking,
carried 126 into a cell assay, and chose one by synergy with metformin. It reports
no enzyme assay, no IC50 against recombinant UXS1, and no binding measurement. Its
UGDH-knockout rescue shows the toxicity needs UDPGA flux; it does not show the
compound touches the enzyme. Plantainoside D is also the only ligand in this set
that trips PAINS (`catechol_A(92)`), and carries a Michael acceptor.

Full argument in `EVIDENCE-AUDIT.md`; the plate that settles it is
`ASSAY-BRIEF.md`.

### 8f. Why there is no free energy calculation here

The method that would answer the ranking question is alchemical free energy in
explicit solvent, with the ligand annihilated rather than compared across charges.
It is not in this paper because this machine cannot run it: OpenFF's toolkit needs
PyTorch, there is no macOS x86 build, and seven ligands at three replicates on
four cores is weeks of wall time.

---

## 9. What actually went wrong

Five failures, in the order they were found:

1. **A search box smaller than the reference ligand.** The control could not adopt
   its own binding mode. This invalidated two passes without producing any error.
2. **A hit count read as evidence.** Survivor counts tracked box volume across
   three boxes. Nothing in the pipeline emitted a warning.
3. **A comparison across incomparable sites.** Three pockets, one table, no
   annotation.
4. **A plausible story left untested.** "The library is wrong" felt explanatory
   and shaped a week of work. It was refuted in one afternoon once a random-sample
   control was added.
5. **A number that was measured but never interrogated.** "88 kcal/mol behind the
   substrate" was quoted for two passes as the project's strongest result. It is
   the electrostatics of a dianion in an arginine pocket. It took one geometric
   check, run in seconds and with no force field, to show that placement could not
   explain it.

None of these are exotic. All five are the kind of thing that a result table
hides, and four of the five were caught only by asking what the control would
score, or where the ligand actually was, rather than what the candidate scored.

---

## 10. What the work does establish

- Vina at this site discriminates substrate from property-matched decoys
  (36/36, p = 0.027), so it is not simply broken.
- Vina at this site does not discriminate drugs from natural products, and neither
  library produces survivors that survive MM/GBSA. It is ranking buried surface.
- **The search works.** Every ligand in the set lands inside the 19-residue
  substrate pocket, 97 to 100 percent buried (pass 8b). Box derivation, site
  choice and search settings are all vindicated.
- **The scoring cannot rank across a charge difference.** UDP's apparent 51 to 88
  kcal/mol lead is its phosphates in an arginine pocket, not affinity (pass 8c).
  No rescoring with the same functional form will fix this.
- **UXS1 is a real target.** 55 percent of LUAD lines depend on it, it ranks in
  the top 7.6 percent of the genome for LUAD essentiality, and the nonessential
  controls sit at -0.015.
- **It has a cell-line biomarker and no clinical one.** UGDH expression predicts
  UXS1 dependency at rho = -0.591 (n = 51 LUAD lines, p < 0.0001), UXS1's own
  expression and UGP2 predict nothing, and no gene in a 593-gene null panel comes
  close. In TCGA LUAD, though, UGDH-high gives HR 0.90 (p = 0.52) adjusted for
  stage, with power to exclude HR > 1.23. Dependency does not imply prognosis.
- Plantainoside D is -74.49 in the same site as everything else, is PAINS-flagged,
  and has no published enzyme assay behind it. It is a literature claim, not a
  computational hit.

## 11. What we would tell the next person

Do not run another library and do not run another rescoring pass. Two libraries,
one designed for the pocket's chemistry, agreed at 5%; the box and the site have
been validated geometrically; and the comparison that looked most decisive is a
charge artifact.

Two things remain, and neither is a docking run:

1. **The enzyme assay** in `ASSAY-BRIEF.md`: 50 mM KPi pH 8.0, 5 mM UDP-GlcA,
   0.5 mM NAD+, quench in 80% methanol, C18 clean-up, 40 mM TBAB + 20 mM
   phosphate pH 5.9, UV at 262 nm. Run plantainoside D as the literature test and
   bictegravir as a negative control. Include 0.01% Triton X-100, a thiol arm and
   a compound-only injection, because the compound is a bis-catechol and will
   otherwise fool the assay. The compound costs $298 for 5 mg, which is enough for
   the whole experiment; UDP-GlcA is 1.18 USD per well; the published controls are
   UDP (29% residual activity) and NADH (34%).
2. **An alchemical free energy calculation** in explicit solvent, with the ligand
   annihilated rather than compared across charges, on hardware this project did
   not have access to.

A screen is not the next step, and neither is a compound. Pass 9 found a
candidate biomarker — UGDH expression, rho -0.591 against UXS1 dependency — and
pass 9b did the two checks that had to follow. Specificity passed: nothing in a
593-gene panel comes close. Translation failed: in TCGA LUAD the adjusted hazard
ratio is 0.90 (p 0.52), with power to exclude anything above 1.23.

So the cohort question is answered, and the answer is that this is a dependency
marker, not a prognostic one. What remains on the target side is not another
cohort analysis. It is a stratified experiment in cells: knock down UXS1 in
UGDH-high versus UGDH-low LUAD lines and measure viability. That is the claim
the paper actually tested, and this project cannot test it without a lab.

---

## Data and code

All in `luad-research/dock/`:

| file | what it is |
|---|---|
| `diagnose.py`, `diag_report.txt` | noise floor and size-bias test (pass 1) |
| `rescore.csv`, `udp_site_scores.csv`, `gll_scores.csv`, `final_shortlist.csv` | passes 2-3 |
| `boxsize_check.py`, `box18_scores.csv` | 15 A versus 18 A (pass 4c) |
| `final_box.py`, `final_box_scores.csv` | crystal-derived box (pass 5) |
| `decoys.py`, `decoy_results.csv` | 36 property-matched decoys (pass 5d) |
| `mmgbsa.py`, `mmgbsa_results.csv` | first MM/GBSA, mixed sites (pass 5f) |
| `extract_poses.py`, `run_two_docks.sh`, `mmgbsa_udp_site.csv` | consistent single-site rescoring (pass 6) |
| `np_library.py`, `np_screen.py`, `np_scores.csv` | natural-product arm (pass 7) |
| `drug_random.csv`, `drug_random_scores.csv` | random drug control arm (pass 7) |
| `library_compare.py`, `library_compare.txt` | the three-arm comparison |
| `footprint.py`, `footprint.csv` | geometric pocket occupancy, all seven ligands (pass 8b) |
| `contacts.py`, `contacts/*.json` | per-residue decomposition, abandoned for the clash reason in 8a |
| `chem_alerts.py`, `chem_alerts.txt` | PAINS/Brenk/NIH structural alerts (pass 8e) |
| `depmap_fetch.sh`, `depmap_strip.py`, `depmap_audit.py`, `depmap_audit.txt` | independent target check against DepMap 24Q4 (pass 8d) |
| `depmap_expr.py`, `depmap_biomarker.py`, `depmap_biomarker.txt` | UGDH expression versus UXS1 dependency (pass 9) |
| `depmap_null.py`, `depmap_null_audit.py`, `depmap_null_audit.txt` | 593-gene null panel for that correlation (pass 9b) |
| `tcga_fetch.py`, `tcga_survival.py`, `tcga_survival.txt` | TCGA LUAD survival test (pass 9b) |

Report: `RESULTS-DOCKING.md` (nine passes, chronological).
Assay: `ASSAY-BRIEF.md`. Evidence audit: `EVIDENCE-AUDIT.md`.
Free-energy plan and budget: `FEP-PLAN.md`. Outreach letters: `OUTREACH.md`.
