# A virtual screen that measured its own failure: UXS1 in lung adenocarcinoma, a charge artifact, and a dependency without a prognosis

**Working manuscript. Computation only. No wet-lab data in this document.**

---

## Abstract

UXS1 (UDP-glucuronate decarboxylase 1) removes the UDP-glucuronic acid that
UGDH produces, and is reported to be required in lung adenocarcinoma (LUAD) and
to be inhibited by a plantainoside identified by virtual screening. Both claims
matter clinically and neither had been checked independently, so we checked
them.

We ran a nine-pass campaign: docking against the UXS1 substrate site (3,417
approved drugs, then 794 natural products and 787 random drugs as controls, at
three successive box definitions, with MM/GBSA rescoring and a
property-matched decoy set), then a geometric audit and checks against public
dependency, proteomic and survival data. The screen produced survivors at every stage and
none survived a control. Survivor count tracked box volume (25, 3, 2 as the box
grew), and the original box could not physically contain the reference ligand.
The apparent advantage of a chemistry-matched library over random drugs was
pre-selection (20.0% versus 5.7%, z = -7.13), not chemistry (4.8% versus 5.7%,
z = -0.83).

A geometric audit then overturned our own conclusion about why. Every ligand in
the set, including all five drugs, sits inside the 19-residue substrate pocket,
97 to 100% buried and reproducing 79 to 100% of the substrate's contacts. The
search worked. The 51 to 88 kcal/mol MM/GBSA margin that had dominated our
reporting is not an affinity difference: the substrate is a dianion making four
arginine salt bridges, and single-trajectory MM/GBSA charges the ligand for
burying charge on top of that. Comparing a dianion to a neutral molecule with
this method is a category error.

Against public data, the target holds and the literature inhibitor does not.
DepMap 24Q4 places UXS1 at the 1,358th most essential of 17,787 genes in LUAD
lines, with 55% of lines crossing the dependency threshold. That lineage
selectivity is marginal under a family-wise shuffle test (p = 0.067), while the
biomarker below survives the same correction. UGDH expression
predicts that dependency at rho = -0.591, and no gene in a 593-gene random panel
comes close. But the biomarker does not translate: in TCGA LUAD the adjusted
hazard ratio for UGDH-high is 0.90 (95% CI 0.67-1.23, p = 0.52) with power to
exclude HR > 1.23, and UGDH and UXS1 co-vary at neither mRNA nor protein level
in tumours. The 2026 paper reporting plantainoside as a UXS1 inhibitor contains
no enzyme assay, no IC50 and no binding measurement; its selection was made by
cell-viability synergy after docking, and plantainoside D is the only ligand in
our set that trips PAINS.

We report this because every failure here produced a confident-looking result,
and three of the five were caught only by asking what the control would score or
where the ligand actually was.

---

## 1. Introduction

UXS1 catalyses the decarboxylation of UDP-glucuronic acid (UDPGA) to UDP-xylose,
the donor that initiates glycosaminoglycan synthesis on proteoglycans. Doshi et
al. (2023) showed that LUAD cells with high UGDH flux accumulate UDPGA and
depend on UXS1 to clear it, and that UXS1 loss is lethal in that setting. Open
Targets lists no approved drug and no clinical candidate against the enzyme.

In 2026, Sui et al. reported that a plantainoside, identified by virtual
screening of 17,676 compounds, is a specific UXS1 inhibitor that synergises with
metformin in cells, organoids and mouse models. That paper is the reason this
work exists: it presents a target with a chemical tool, and both halves are
checkable.

This manuscript reports what happened when we tried to reproduce the
computational half and to validate the biological half against public data. The
docking campaign failed, and the way it failed is the most transferable result
here: five distinct, ordinary errors, each of which produced a table that looked
like progress. The target validation succeeded, but only inside the subset the
mechanism predicts. The clinical translation failed.

We have tried to write this so that a reader can see which conclusions survived,
which were retracted, and what evidence did the retracting. Where a claim is
untested we say so rather than implying the opposite.

---

## 2. Results

### 2.1 The screen produced candidates, and every one of them was an artifact

Three thousand four hundred and seventeen approved drugs were docked against
the 2B69 UDP site. Pass 1 first established that the scoring had a signal:
search noise between exhaustiveness 1 and 8 was 0.83 kcal/mol, seed-to-seed noise
at exhaustiveness 8 was 0.14 kcal/mol, and the higher exhaustiveness won in 26 of
30 compounds. A size-bias hypothesis was tested and refuted (R² = 0.006).

The screen returned 25 candidates. That number was wrong, and the reason was
geometric: the 15 Å box could not contain NAD, whose long axis is 16.8 Å. The
reference ligand was being scored in a box that prevented it from adopting its
own binding mode.

Re-running at 18 Å cut 25 candidates to 3. Deriving the box from the
crystallographic ligand extents cut it to 2. The candidate count was a function
of box volume, and no box is neutral.

| box | survivors |
|---|---:|
| 15 Å (original) | 25 |
| 18 Å | 3 |
| crystal-derived | 2 |

### 2.2 The library hypothesis was tested and refuted

The decoy result suggested a different story: of 3,417 approved drugs, 3
resemble NAD in size and 36 resemble UDP, so a nucleotide pocket had little to
select from. A natural-product library should do better.

It was built and tested rather than assumed. 794 ChEMBL natural products, 130
carrying a six-membered oxygen ring, against 787 randomly sampled approved drugs
and the original 300 pre-filtered drugs, same receptor, box, settings and seed.

| arm | n | beat UDP | rate | best | median |
|---|---:|---:|---:|---:|---:|
| pre-filtered drugs | 300 | 60 | 20.0% | -12.24 | -8.87 |
| random drugs | 787 | 45 | 5.7% | -11.45 | -7.63 |
| natural products | 794 | 38 | 4.8% | -10.97 | -8.16 |

Natural products and random drugs were indistinguishable (z = -0.83). The 20%
that made the library story persuasive was pre-selection: those 300 molecules had
already survived a 15 Å screen scored by the same function (z = -7.13).

### 2.3 The failure was not search

Seven passes treated the failure as a searching problem, and every fix was a fix
to the search. Pass 8 asked where the poses actually are.

Energy decomposition of the poses as docked produced van der Waals terms of
+75 kcal/mol for dabrafenib and +59 for dolutegravir — impossible for a bound
complex. The cause is mechanical: vina softens the repulsive wall, so its
top-ranked poses can hold atoms slightly inside one another, and the MM/GBSA
pass had minimised them away before scoring. Counting protein-ligand heavy-atom
pairs closer than 3.0 Å found 1 to 14 per pose, in every ligand including UDP.
That method was abandoned at four of seven ligands.

Geometry answered the question instead: heavy atoms only, contact at 4.5 Å, no
force field.

The UDP footprint is 19 residues: PRO81, TYR84, GLU120, ARG144, ASN176, GLY187,
ARG188, VAL189, ASN192, PHE193, THR204, VAL205, TYR206, GLN211, ARG213, ILE247,
ALA270, ASP273, ARG277.

| ligand | contacts | shared with UDP | % of footprint | buried |
|---|---:|---:|---:|---:|
| plantainoside D | 27 | 19 | 100.0% | 100% |
| UDP | 19 | 19 | 100.0% | 100% |
| dolutegravir | 21 | 18 | 94.7% | 97% |
| NAD | 28 | 18 | 94.7% | 100% |
| dabrafenib | 27 | 16 | 84.2% | 97% |
| bictegravir | 22 | 15 | 78.9% | 100% |
| lumacaftor | 25 | 15 | 78.9% | 100% |

![Figure 1](figures/fig1_footprint.png)

**Figure 1.** Every ligand sits in the UDP pocket. Fraction of the 19-residue UDP
footprint contacted, with raw contact counts. The test is partly circular, since
all poses came from a box centred here, so it refutes "the drugs bind elsewhere"
rather than validating the box.

Every ligand is in the pocket. One caveat limits this: all poses came from a box
centred here, so the test is partly circular. It kills the explanation that the
drugs were binding elsewhere; it does not independently validate the box, which
pass 5 did from the crystal ligand's extents.

### 2.4 The 51-88 kcal/mol margin is a charge artifact

If every ligand is in the same pocket, the margin has to come from the scoring
function.

| ligand | MM/GBSA (kcal/mol) | behind UDP |
|---|---:|---:|
| UDP | -156.05 | - |
| NAD | -125.61 | 30.4 |
| plantainoside D | -74.49 | 81.6 |
| bictegravir | -68.15 | 87.9 |
| dabrafenib | -66.85 | 89.2 |
| dolutegravir | -55.15 | 100.9 |
| lumacaftor | -51.45 | 104.6 |

![Figure 2](figures/fig2_mmgbsa.png)

**Figure 2.** The margin is charge. Single-site MM/GBSA for seven ligands. UDP
(highlighted) is a dianion making four arginine salt bridges; a neutral drug
cannot collect that term, and OBC2 charges it again for burying charge.

UDP at pH 8 is a dianion. In this pocket it makes salt bridges to ARG144,
ARG188, ARG213 and ARG277. A neutral drug cannot collect that term, and OBC2
charges the ligand again for burying charge. An 88 kcal/mol margin is roughly
10^64 in affinity; UDP's Km is micromolar. The number is the electrostatics of a
dianion, not a measured difference.

**This narrows our own earlier verdict.** The pipeline produced no evidence for a
drug. It is not capable of producing evidence against one when the comparison
crosses a charge difference. What survives is what compared like with like: the
decoy test (UDP beat 36/36 property-matched neutral decoys, p = 0.027), the
library comparison, the pre-selection effect, and the box-volume effect.

### 2.5 The target holds up

DepMap 24Q4, CRISPR Chronos, 53 LUAD lines with a UXS1 score.

| statistic | value |
|---|---:|
| mean gene effect, LUAD | -0.633 |
| dependent (<= -0.5) | 29/53 (55%) |
| strongly dependent (<= -1.0) | 11/53 (21%) |
| non-LUAD mean (n=1,125) | -0.284 |
| nonessential controls in LUAD (n=725) | -0.015 |
| common-essential controls in LUAD (n=1,231) | -1.069 |
| rank among 17,787 genes | 1,358 (92.4th percentile) |

![Figure 3](figures/fig3_depmap.png)

**Figure 3.** UXS1 dependency in LUAD. (a) Chronos gene-effect density for LUAD
against all other lineages. (b) UGDH expression against UXS1 dependency in the
53 LUAD lines that carry CRISPR data. Both panels are drawn from the DepMap 24Q4
files by `mkfig.py`.

**Tested against chance, the enrichment is marginal.** Shuffle the lineage labels
2,000 times, take the most selective gene out of 17,916 each time: the
best-by-chance median is -0.233 and the most extreme is -0.530. UXS1's -0.349
beats only 6.75% of those shuffles, a family-wise p of 0.067.

The test is calibrated rather than merely harsh. In the same framework KRAS in
pancreatic lines reaches -1.33, far past the null, so the machinery can detect a
true lineage dependency. It does not detect this one.

What survives is narrower and still worth having: UXS1 is a dependency in LUAD —
29 of 53 lines cross -0.5, against -0.015 for nonessential controls — but
"specifically a LUAD dependency" is a description of the mean difference, not a
result that clears a family-wise bar.

**And LUAD is first, but not by much.** Ranking every cancer type with at least
eight lines: LUAD -0.633, then BRCA -0.603, CCOV (ovarian) -0.597, and IDC (also
breast) -0.580, all within 0.06. Whatever UXS1 is in LUAD, it is not unique to
LUAD. A stricter run, restricted to types with at least fifteen lines and ranked
by rank correlation, puts LUAD second of 25 behind cholangiocarcinoma, so the
"first" in this table is a function of the threshold.

The dependency is LUAD-enriched but not LUAD-wide. Named lines:

| line | UXS1 Chronos |
|---|---:|
| NCI-H2126 | -2.176 |
| NCI-H358 | -1.106 |
| A549 | -0.469 |
| Calu-6 | -0.212 |
| NCI-H1975 | -0.147 |
| HCC-827 | -0.089 |

Three of six common LUAD lines are insensitive, and A549 — the paper's main line
— sits just above threshold. "Required in LUAD" is properly "required in a
substantial subset of LUAD".

### 2.6 The mechanism predicts a biomarker, and the prediction holds

The flux model implies that UGDH expression should track UXS1 dependency.
Spearman with a 20,000-shuffle permutation p.

| lines | expression | rho versus UXS1 dependency | p |
|---|---|---:|---:|
| LUAD (n=51) | **UGDH** | **-0.591** | < 0.0001 |
| LUAD (n=51) | UXS1 | +0.057 | 0.69 |
| LUAD (n=51) | UGP2 | -0.012 | 0.93 |
| all lines (n=1,103) | UGDH | -0.258 | < 0.0001 |
| LUAD (n=51) | UGDH+UGP2 | -0.339 | – |
| LUAD (n=51) | UGDH−UGP2 | -0.465 | – |

UGDH tertiles in LUAD: -0.388 (low) versus -0.977 (high).

**The subset is testable, and it holds.** The low third averages -0.388, the high
third -0.977, a difference of -0.589. Shuffling UGDH within LUAD 2,000 times puts
the null difference at -0.005 (5th percentile -0.293), so p = 0.001; a one-sided
Mann-Whitney gives 1.7e-4.

This is the claim that survives everything else in this paper: not "UXS1 is a LUAD
dependency", which is marginal, but "UXS1 is a dependency in UGDH-high LUAD",
which is strong. They are different sentences and only the second one is earned.

**The cut is not a fishing expedition.** Drawn at the median the split is -0.826
versus -0.397 (p = 5.6e-4); at the quartile, -0.940 versus -0.299 (p = 1.1e-4).
The tertile is the middle choice, not a lucky one. No two-gene score does better:
UGP2 alone is flat (-0.012) and every combination of UGDH with UGP2 or UXS1 is
weaker than UGDH alone (-0.591). Taking the best of those six scores and comparing
it against a null that also takes the best of six each time gives p = 0.0002, so
the search is paid for.

**UGDH and KEAP1 are not the same cut.** The published mechanism (Gebru et al.,
*Cancer Res* 2025) puts KEAP1 loss upstream of NRF2, and NRF2 upstream of UGDH. In
these 51 lines the KEAP1-mutant group is small and only trends (n=8, -0.878 versus
-0.577, p = 0.056), though it does express more UGDH (+1.00, p = 0.040) as the
model predicts. The practical difference is what each cut selects: of the 17
UGDH-high lines, 6 are KEAP1-mutant and 11 are KEAP1-wild-type yet still average
-0.944. Selecting on KEAP1 would miss two thirds of the dependent group that UGDH
finds. UGDH is the broader marker here, not the better mechanism.

**It is not a pan-cancer marker.** The same split, applied to 25 cancer types
with at least 15 lines, leaves two standing after Bonferroni correction across the
25: LUAD (-0.591) and intrahepatic cholangiocarcinoma (n=22, -0.641, corrected
p = 0.025). The intermediate cancers trend without surviving (LUSC -0.513, SCLC
-0.487, BRCA -0.480, corrected p = 1). Pooled over all 1,084 lines, UGDH still
predicts dependency in KEAP1-wild-type cells (n=1,065, rho -0.253, p = 4.9e-17)
but far more weakly than in KEAP1-mutant ones (n=19, rho -0.711). The mutation
does not explain the whole signal, and the wild-type signal is too weak to select
on. The bile-duct hit is one of 25 tests and needs replication before anyone
reads it as a second indication.

**It replicates.** DepMap 26Q3, a later release with reprocessed screens, gives
LUAD -0.629 (n=51) where 24Q4 gave -0.591, and IHCH -0.706 (n=22) where 24Q4 gave
-0.641. Both move in the same direction and stay inside 0.07 of the earlier
figure, and types that did not survive before stay put (LUSC -0.558, BRCA -0.488).
A later release is an independent measurement, not an independent cohort, so this
rules out a release artefact and not a chance result in 25 tests.

Both null rows are informative. UXS1's own expression says nothing about UXS1
dependency, ruling out the expression-essentiality artefact. UGP2, one step
upstream, says nothing either, so the signal is the UDPGA-generating step rather
than general pathway activity.

**Specificity.** A random 600-gene panel was drawn and 593 of its genes scored
identically.

| | LUAD | all lines |
|---|---:|---:|
| genes scored | 593 | 593 |
| mean rho | -0.000 | +0.005 |
| sd | 0.158 | 0.054 |
| 1st percentile | -0.378 | -0.113 |
| UXS1 | -0.591 | -0.258 |
| genes as extreme | 1 of 593 | 1 of 593 |

That one gene is UXS1. No other gene in the panel reaches it.

The same data give the sharper version. Recomputing the correlation for every
panel gene plus UGDH on the same 51 lines puts **UGDH first of 602**, with the
second best (RAB15) at -0.370 against UGDH's -0.591. Shuffling the dependency
values 20,000 times gives a permutation p below 5e-5, and a Bonferroni correction
over 602 genes still leaves it under 0.030.

So the biomarker survives the correction that the lineage claim does not. That is
the cleanest summary of this project: the mechanism holds in cell lines, the
clinical claim does not, and the selectivity claim was never as strong as its
number suggested.

### 2.7 The biomarker does not translate to patients

TCGA LUAD PanCancer Atlas via cBioPortal: 497 patients with expression and
survival, 180 deaths. Cox adjusted for age, sex and stage, fitted by
Newton-Raphson on the Breslow partial likelihood.

| comparison | n | result | p |
|---|---:|---|---:|
| UGDH high vs low, log-rank | 248 vs 249 | median OS 49.3 vs 49.3 months | 0.97 |
| UXS1 high vs low, log-rank | 248 vs 249 | median OS 49.1 vs 52.6 months | 0.61 |
| UGDH high, Cox adjusted | 485 (177 deaths) | HR 0.90 (0.67-1.23) | 0.52 |
| log2 UGDH per doubling, adjusted | 485 | HR 1.07 (0.96-1.20) | 0.23 |
| high UGDH and low UXS1 vs rest | 123 vs 374 | median OS 47.8 vs 49.3 months | 0.18 |
| stage III/IV, adjusted | 485 | HR 2.56 (1.86-3.51) | < 0.0001 |

![Figure 4](figures/fig4_tcga.png)

**Figure 4.** Survival in TCGA LUAD. (a) UGDH high against low, median split,
p = 0.97. (b) Stage III/IV against I/II in the same patients: the control that
says the survival code works.

Two things make this a real negative: the stage positive control behaves
(chi² = 40.4, p = 2e-10), and with 177 events the interval excludes any hazard
ratio above 1.23.

**Protein instead of mRNA.** CPTAC LUAD (Cell 2020), 110 tumours with mass-spec
proteomics:

| comparison | n | rho | p |
|---|---:|---:|---:|
| UGDH protein vs UXS1 protein | 110 | +0.074 | 0.44 |
| UGDH mRNA vs UXS1 mRNA, same samples | 110 | +0.017 | 0.86 |
| UGDH mRNA vs UGDH protein, sanity check | 110 | **+0.881** | < 0.0001 |
| UGDH protein, stage I/II vs III/IV | 63 vs 13 | medians -0.451 vs -0.915 | 0.54 |

![Figure 5](figures/fig5_cptac.png)

**Figure 5.** CPTAC LUAD, 110 tumours. (a) UGDH against UXS1 protein. (b) UGDH
mRNA against protein: the sanity check that makes (a) interpretable. (c)
p-UGDH(S476) against total UGDH; the site mostly reports how much enzyme is
there. (d) p-UGDH(S476) against UXS1 protein: the mechanism's own prediction.

mRNA and protein for the same gene agree at 0.881, so the data are sound. In that
data UGDH and UXS1 do not co-vary at either level.

**Conclusion:** a dependency marker, not a prognostic one. Dependency and
prognosis are different claims, and both were tested.

### 2.8 The site the paper named, measured at last

An earlier draft of §2.7 reported p-UGDH(S476) as untested. That was a wrong
reading of an API, not a gap in the data: cBioPortal exposes per-site identifiers, and UGDH
has three phospho entities in the CPTAC LUAD phosphoproteome (T49, T91, S476).
So the paper's own site is measurable, and it was measured.

| comparison | n | rho | p |
|---|---:|---:|---:|
| p-S476 vs total UGDH protein | 110 | **+0.553** | 3.8e-10 |
| p-S476 vs UXS1 protein | 110 | -0.031 | 0.75 |
| p-S476 / total UGDH vs UXS1 protein | 110 | +0.205 | 0.032 |
| p-S476 by stage, III/IV vs I/II | 63 vs 13 | medians +0.069 vs -0.370 | 0.90 |

![Figure 6](figures/fig6_phospho.png)

**Figure 6.** p-UGDH(S476) in CPTAC LUAD. (a) The site against total UGDH: the
phospho readout is partly an abundance readout. (b) Against UXS1 protein: flat.
(c) Against stage.

Three things follow.

The site is measurable and it is not noise — it tracks total UGDH at 0.553. That
is also a warning: any study relating p-S476 to something else must normalise by
enzyme abundance, or it is partly measuring how much UGDH the tumour contains.

Normalised, the relation to UXS1 is +0.205 at a nominal p of 0.032, and 0.096
with a Bonferroni correction for the three tests in this block. The direction is
the one the mechanism predicts — more phospho, more UXS1 — but the effect is
small and it does not survive correction. It is the weakest kind of supportive
signal, and calling it confirmation would be wrong.

Against stage there is nothing.

### 2.9 The published inhibitor has no enzyme-level evidence

Sui et al. screened 17,676 TargetMol compounds: Glide SP, then XP, then MM/GBSA,
then a PLIF filter (MM/GBSA < -40, XP < -6) leaving 430, then clustering to 183,
then visual inspection to 126, then a high-content cell screen at 10 µM scored
by synergy with metformin. One compound emerged.

Steps 1 through 7 are docking. Step 8 is cell viability. No step measures UXS1
enzyme activity.

The methods contain no purified-enzyme assay, no IC50 against recombinant UXS1
and no binding measurement. The UDPGA and UDP-xylose measurements are cell and
tissue metabolomics, which report pool sizes rather than rates. Three of 23
method sections were not retrievable in our extracts, so we do not claim an assay
is absent — but the funnel above does not use one, and no IC50 appears in the
results or abstract.

The UGDH-knockout rescue — UGDH-null cells resist plantainoside — shows the
toxicity needs UDPGA flux. It does not show the compound touches UXS1. Any
protein whose inhibition is lethal only when UDPGA is high satisfies the same
test, and UDPGA is the donor for the whole glycosyltransferase family.

The paper says "plantainoside" and never assigns a letter; plantainosides A-F
exist. We docked plantainoside D (CAS 147331-98-4), the commercially available
one. That is an assumption the paper does not resolve.

**Chemical alerts.** Running the standard RDKit catalogs on all seven ligands:
plantainoside D is the only one flagged — PAINS `catechol_A(92)`, plus Brenk
catechol and Michael acceptor. It is a bis-catechol bearing a caffeoyl ester,
the chemotype that produces thiol-reactive, redox-cycling, aggregation-driven
false positives. The three approved drugs are clean.

**The combination claim is not testable with public data.** Metformin is absent
from GDSC release 8.5's 621-compound oncology list, DepMap's PRISM files sit
behind a bot check, and PRISM is single-agent at micromolar while metformin's
metabolic effects need millimolar.

### 2.10 What the campaign cost and produced

| resource | amount |
|---|---:|
| compounds docked, first screen | 3,417 |
| compounds docked, control arms | 300 + 787 + 794 |
| MM/GBSA single-site evaluations | 7 |
| passes spent treating the failure as a search problem | 7 |
| compounds advanced to assay | 1, and by the literature, not by us |

The output is not a lead. It is a validated target, a validated biomarker, a
refuted biomarker application, and a pipeline documented with the controls that
broke it.

---

## 3. Discussion

The docking campaign failed in five distinct ways, and each produced a
confident-looking table.

1. A search box smaller than the reference ligand. The control could not adopt
   its own binding mode, and nothing in the pipeline emitted a warning.
2. A survivor count read as evidence, when it tracked box volume.
3. A comparison across incomparable sites: three pockets in one table.
4. A plausible story — "the library is wrong" — that shaped a week of work and
   died in one afternoon once a random-sample control existed.
5. A number measured but never interrogated. "88 kcal/mol behind the substrate"
   was quoted for two passes as the project's strongest result. It is the
   electrostatics of a dianion in an arginine pocket, and one geometric check
   with no force field showed that placement could not explain it.

The transferable lesson is about the direction of attention. Four of the five
were caught by asking what the control would score, or where the ligand actually
was, rather than what the candidate scored. A pipeline that reports only
candidates cannot catch any of them.

On the biology, the two halves of the published story separate cleanly. The
dependency is real inside the subset the mechanism predicts: 55% of LUAD lines
cross the threshold, UGDH expression says which ones at rho -0.591, and a
593-gene null panel shows that correlation is specific. The
inhibitor is not: there is no enzyme-level measurement behind it, and the
compound carries the structural alerts of a promiscuous inhibitor.

The most useful negative here concerns the biomarker. A strong cell-line
dependency correlation survived genetic-null testing and still failed to
translate into patient survival, with adequate power to exclude a meaningful
effect. Expression-level biomarkers derived from dependency data need that test
before they are used to select patients.

### What would settle the remaining questions

- **Is plantainoside D a UXS1 inhibitor?** One plate, one enzyme, one readout.
  Protocol, controls and suppliers in `ASSAY-BRIEF.md`. The compound costs $298
  for 5 mg; the enzyme is the expensive reagent, which is why an academic lab
  that expresses its own is the right route (`OUTREACH.md`).
- **Do the drugs bind at all?** Absolute binding free energy in explicit solvent,
  with each ligand annihilated rather than compared across charges. About $400
  for a screening-grade answer with a validation gate (`FEP-PLAN.md`). This
  machine cannot run it.
- **Is the dependency real in cells?** Knock down UXS1 in UGDH-high versus
  UGDH-low LUAD lines and measure viability. That is the paper's own experiment,
  and it needs a lab.

---

## 4. Methods

### 4.1 Structures and receptor preparation

2B69 (1.21 Å, UXS1 wild type with NAD and two UDP molecules) was the primary
receptor. The catalytic mutants 4LK3 and 4M55 were rejected: a mutated active
site cannot score wild-type ligands. 4GLL was used early for the substrate site
and abandoned after the deposited coordinates showed the pocket open and
unformed.

Receptor preparation used PDBFixer with `missingResidues = {}` — heavy atoms
rebuilt only, no loops invented where the crystal is silent — followed by
hydrogen addition with amber14SB.

### 4.2 Docking

AutoDock Vina, exhaustiveness 8, seed fixed. Box definitions: 15 Å cube
(original), 18 Å cube, and a box derived from the crystallographic ligand extents
(centre 50.48, 21.14, 23.36; size 19.5 × 16.2 × 16.8). Ligands were prepared with
RDKit and Meeko.

### 4.3 MM/GBSA

Single-trajectory MM/GBSA in OpenMM 8.3.1 with amber14SB, OBC2 implicit solvent
and OpenFF 2.1.0 for ligands. The complex is minimised (600 steps), then
E(complex), E(protein) and E(ligand) are evaluated at the same minimised
coordinates, so no spurious strain term enters. No entropy term is included and
ligand atoms carry default OBC2 radii, so only the ordering is interpretable —
and, as pass 8c shows, only within a charge class.

### 4.4 Geometric footprint

Heavy atoms only; a residue is a contact if any of its heavy atoms is within
4.5 Å of any ligand heavy atom. Clash metric: protein-ligand heavy-atom pairs
closer than 3.0 Å.

### 4.5 DepMap analysis

DepMap 24Q4 public files from figshare. The 429 MB gene-effect matrix and the
507 MB expression matrix are streamed in a single pass each and never stored.
LUAD is `OncotreeCode == "LUAD"` (91 models). Correlations are Spearman with
20,000-shuffle permutation p-values. The null panel samples 600 genes with a
fixed seed.

### 4.6 Survival analysis

TCGA LUAD PanCancer Atlas via the cBioPortal public REST API. Kaplan-Meier with
a two-group log-rank test; Cox proportional hazards with Breslow ties fitted by
Newton-Raphson with step halving, standard errors from the information matrix at
the solution. Stage was collapsed to I/II versus III/IV; complete cases only.

### 4.7 Proteomics

CPTAC LUAD (Cell 2020) protein quantification via cBioPortal,
`luad_cptac_2020_protein_quantification` (log2). mRNA from the same study for
comparison. The phosphoproteome is not addressable by gene through the
molecular-data fetch endpoint, but it is addressable per site through
`generic-assay-meta` and `generic-assay-data`; that is how p-UGDH(S476) was read
in §2.8. Sites are identified by stable id (here `NP_003350.1_1_1_476_476`).

### 4.8 Structural alerts

RDKit `FilterCatalog` with the PAINS, Brenk and NIH catalogs, plus the standard
descriptor set.

---

## 5. Limitations

- **No experimental data.** Every result here is computational or derived from
  public datasets. The one decisive experiment has not been run.
- **The footprint test is partly circular**, because all poses came from the same
  box. It refutes "the drugs bind elsewhere" and does not validate the box.
- **MM/GBSA ranks within a charge class only.** No free-energy calculation was
  performed; the reasons are hardware, and they are stated.
- **The docking is a ranking exercise, not a binding prediction.** Five hundred
  compounds and nine passes produced no molecule worth testing on docking
  evidence alone.
- **p-UGDH(S476) is one cohort, one site.** It was measured in §2.8, but from a
  single proteomic study and without site stoichiometry. It neither confirms nor
  refutes the causal claim; it shows a weak, uncorrected correlation in tumours.
- **Single cohort for survival**, retrospective, no treatment adjustment, median
  splits. It can weaken a claim; it cannot establish a competing one.
- **Plantainoside D is an assumption.** The paper does not specify which
  plantainoside.
- **The cells used by the paper were not available to us.** ATCC will not sell
  A549 or PC9 to an individual, so the cell-level claims are untested.

---

## 6. Data and code availability

All code and intermediate data are in this repository. The analysis is
reproducible from public sources with no credentials:

| file | purpose |
|---|---|
| `dock/diagnose.py`, `dock/diag_report.txt` | noise floor, size bias |
| `dock/rescore.py`, `dock/udp_screen.py`, `dock/final_box.py` | the screens |
| `dock/decoys.py`, `dock/decoy_results.csv` | 36 property-matched decoys |
| `dock/mmgbsa.py`, `dock/mmgbsa_udp_site.csv` | single-site MM/GBSA |
| `dock/np_library.py`, `dock/np_screen.py`, `dock/library_compare.py` | library arms |
| `dock/contacts.py`, `dock/footprint.py`, `dock/footprint.csv` | where the poses are |
| `dock/chem_alerts.py`, `dock/chem_alerts.txt` | PAINS/Brenk/NIH |
| `dock/depmap_strip.py`, `dock/depmap_audit.py` | DepMap dependency audit |
| `dock/depmap_expr.py`, `dock/depmap_biomarker.py` | UGDH biomarker |
| `dock/depmap_null.py`, `dock/depmap_null_audit.py` | 593-gene null panel |
| `dock/tcga_fetch.py`, `dock/tcga_survival.py` | TCGA survival |
| `dock/cptac_protein.py` | protein-level check |
| `dock/cptac_phospho.py` | p-UGDH(S476) |
| `dock/mkfig.py`, `dock/mkhtml.py` | the figures and this document |
| `code/selective_deps.py` | the dependency screen, any lineage |

Supporting documents: `RESULTS-DOCKING.md` (nine passes, chronological, including
every retraction), `EVIDENCE-AUDIT.md` (target and literature audit),
`ASSAY-BRIEF.md` (the plate), `FEP-PLAN.md` (the free-energy calculation),
`OUTREACH.md` (the letters).

---

## 7. Corrections

Every error found after a document was written is listed in `CORRECTIONS.md` with
its date and what it says now. Three are material:

1. **The cancer-type ranking mislabelled CCOV as colorectal.** CCOV is ovarian
   epithelial tumour, and the fifth entry was IDC, also breast — so an earlier
   draft listed breast twice and invented a colorectal result. Corrected in §2.5.
2. **The audited paper was unnamed.** It is Sui et al., *Advanced Science* 2026,
   DOI 10.1002/advs.202510542. An unnamed source cannot be checked.
3. **The headline was worded more strongly than the data.** "UXS1 is a LUAD
   dependency" (family-wise p = 0.067) became "UXS1 is a dependency in UGDH-high
   LUAD" (p = 0.001). That is the correction that changed the conclusion.

One apparent error was checked and found correct: the model table's primary-disease
field calls IHCH models "Intraductal Papillary Neoplasm of the Bile Duct", but the
subtype field says intrahepatic cholangiocarcinoma for all 31 models and the lines
are HuH28 and HuCCT1. No change.

## 8. References

1. Doshi M. et al. Disruption of sugar nucleotide flux drives Golgi malfunction
   and cell death in lung cancer. *Nature* (2023). doi:10.1038/s41586-023-06676-3
2. Sui et al. Targeting UXS1-dependent glucuronate detoxification potentiates
   metformin's anti-tumour efficacy in lung adenocarcinoma. *Advanced Science*
   (2026). PMC13336104.
3. Baell J. B., Holloway G. A. New substructure filters for removal of pan assay
   interference compounds (PAINS). *J Med Chem* 53, 2719-2740 (2010).
4. Brenk R. et al. Lessons learnt from assembling screening libraries for drug
   discovery for neglected diseases. *ChemMedChem* 3, 435-444 (2008).
5. Dempster J. M. et al. Chronos: a cell population dynamics model of CRISPR
   experiments. *Genome Biol* 22, 343 (2021).
6. Gillette M. A. et al. Proteogenomic characterization reveals therapeutic
   vulnerabilities in lung adenocarcinoma. *Cell* 182, 200-225 (2020).
7. The Cancer Genome Atlas Research Network. Comprehensive molecular profiling of
   lung adenocarcinoma. *Nature* 511, 543-550 (2014).
8. Liu Z. et al. Structure and mechanism of human UDP-xylose synthase: evidence
   for a promoting role of sugar ring distortion. *J Biol Chem* 287, 35565-35578
   (2012).
9. Cerami E. et al. The cBioPortal for cancer genomics. *Cancer Discov* 2, 401-404
   (2012).
10. Yang W. et al. Genomics of Drug Sensitivity in Cancer (GDSC): a resource for
    therapeutic biomarker discovery. *Nucleic Acids Res* 41, D955-D961 (2013).
