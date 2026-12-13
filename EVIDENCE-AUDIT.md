# Evidence audit: is UXS1 a real target, and is plantainoside a real inhibitor?

Two different claims have been carrying this project. They have very different
amounts of evidence behind them, and until now both were taken on trust.

- **Claim A: UXS1 is required in lung adenocarcinoma.** This came from one paper
  and was never checked.
- **Claim B: plantainoside inhibits UXS1.** This also came from one paper, and it
  is the reason plantainoside D is the only compound still worth a plate.

They are not equally supported. Claim A survives. Claim B does not survive in the
form it was published.

---

## 1. Claim A, checked against DepMap

DepMap 24Q4 measures the same thing the paper claims: what happens to a cancer
cell line when the gene is knocked out. It covers 1,178 lines with a CRISPR
Chronos score for UXS1, 53 of them LUAD. Chronos −1 means "as essential as the
median common-essential gene"; 0 means "knocking it out does nothing".

Reproduce: `depmap_fetch.sh` then `depmap_audit.py` (fetches the public 24Q4
files, streams the 429 MB matrix in one pass, writes `depmap_audit.txt`).

### UXS1 in LUAD lines

| statistic | value |
|---|---:|
| lines scored | 53 |
| mean | −0.633 |
| median | −0.554 |
| range | +0.063 to −2.176 |
| dependent (≤ −0.5) | 29/53 (55%) |
| strongly dependent (≤ −1.0) | 11/53 (21%) |

### Is that LUAD-specific, or just what every gene looks like?

| set | mean | n |
|---|---:|---:|
| LUAD lines | −0.633 | 53 |
| all other lineages | −0.284 | 1,125 |
| nonessential control genes, in LUAD lines | −0.015 | 725 |
| common-essential control genes, in LUAD lines | −1.069 | 1,231 |

UXS1 is the 1,358th most essential of 17,787 genes measured in these same LUAD
lines, i.e. more essential than 92.4% of the genome. Of the 725 nonessential
controls, 724 are less essential than UXS1 and one is more. Against the
common-essential set it sits below the median, so it is a moderate dependency,
not a pan-essential gene.

The LUAD-versus-rest gap is −0.349. That is the selectivity the paper claims, and
it is real.

### The part that weakens the story

The dependency is not LUAD-wide, it is a subset. Named lines:

| line | UXS1 Chronos |
|---|---:|
| NCI-H2126 | −2.176 |
| NCI-H358 | −1.106 |
| A549 | −0.469 |
| Calu-6 | −0.212 |
| NCI-H1975 | −0.147 |
| HCC-827 | −0.089 |

Three of the six commonest LUAD lines are effectively insensitive. A549, which is
the main line in the paper, sits at −0.469, just above the dependency threshold.
So "UXS1 is required in LUAD" is better stated as "UXS1 is required in a
substantial subset of LUAD lines, and LUAD is more dependent on it than other
lineages".

That is still a good target thesis. It is a weaker one than the paper's framing,
and it argues the opposite of what a screen needs: a target this heterogeneous
needs a biomarker, not a compound.

### One caveat that cuts the other way

DepMap knocks the gene out in standard culture. The paper's model says dependence
appears when UGDH is active and UDPGA is being produced. DepMap does not
manipulate UGDH, so if the paper is right the DepMap numbers should *understate*
the dependency. The measured 55% is therefore a floor, not a ceiling.

**Verdict on claim A: supported.** Moderate, LUAD-enriched, strongly
line-dependent.

### The biomarker the paper's model predicts, tested

The paper is not claiming that UXS1 is essential everywhere. It claims a flux
mechanism: UGDH makes UDPGA, high UGDH means high UDPGA, and a cell drowning in
UDPGA cannot survive losing the enzyme that clears it. That mechanism makes a
falsifiable prediction about public data — **UGDH expression should track UXS1
dependency** — so it was tested rather than quoted.

`depmap_expr.py` streams the 507 MB expression matrix and pulls three columns;
`depmap_biomarker.py` correlates them against the same Chronos scores, Spearman
with a 20,000-shuffle permutation p-value.

| lines | expression | rho versus UXS1 dependency | p |
|---|---|---:|---:|
| LUAD (n = 51) | **UGDH** | **-0.591** | **< 0.0001** |
| LUAD (n = 51) | UXS1 | +0.057 | 0.69 |
| LUAD (n = 51) | UGP2 | -0.012 | 0.93 |
| all lines (n = 1,103) | UGDH | -0.258 | < 0.0001 |

UGDH tertiles in LUAD: low -0.388, high -0.977, a difference of **-0.589**.

Three things make this trustworthy.

1. **The effect is large.** rho -0.59 across 51 lines is not a trend, it is the
   dominant axis of the data.
2. **UXS1's own expression predicts nothing** (+0.057, p = 0.69). This is the
   classic expression-is-not-essentiality trap, and its absence here means the
   UGDH correlation is not the artefact of "highly expressed genes look
   essential".
3. **UGP2 predicts nothing either** (-0.012). UGP2 sits immediately upstream of
   UGDH in the same pathway, so if the signal were just "glucuronate pathway
   activity" UGP2 would show it. It is UGDH specifically — the step that makes
   UDPGA — which is exactly what the mechanism says it should be.

Caveat, and it is a real one: expression is not flux, and DepMap is not the
paper's p-UGDH(S476) measurement. The site itself is tested two subsections
down; it does not rescue this.

This converts "uxS1 is a LUAD dependency" into "uxS1 is a dependency in
UGDH-high LUAD". That is a patient-selection hypothesis, and it is cheap to
check, so the next two subsections check it — one for specificity, one for the
patient side. They give different answers.

### But is that correlation specific, or is it global?

The obvious objection: high UGDH may simply mark cell lines that are broadly more
dependent on everything, in which case *any* gene would show the same
correlation and the result is about growth rate, not about UXS1.

The only honest way to answer that is the whole distribution, not another
hand-picked control. `depmap_null.py` takes a random 600-gene panel, and
`depmap_null_audit.py` computes the identical correlation for every gene.

| | LUAD lines | all lines |
|---|---:|---:|
| genes with a usable rho | 593 | 593 |
| mean rho across genes | -0.000 | +0.005 |
| sd | 0.158 | 0.054 |
| 1st percentile | -0.378 | -0.113 |
| **UXS1** | **-0.591** | **-0.258** |
| genes as extreme as UXS1 | 1 of 593 | 1 of 593 |

That one gene is UXS1 itself: **no other gene in the panel reaches it.** In LUAD
lines the effect sits beyond the 1st percentile of a two-sided distribution; in
all lines it is 4.8 standard deviations from the mean.

Pass 9 survives the confounder. The correlation is specific to UXS1 and is not a
marker of generalised dependence.

### Does it hold in patients? It does not

A cell-line dependency correlation is not a clinical result, and the 2026 paper
also claims that patients with high UGDH and low UXS1 had a poorer prognosis.
That is directly testable, so it was tested.

Source: cBioPortal public API, TCGA LUAD PanCancer Atlas, 497 patients with
expression and overall survival, 180 deaths. Median split on UGDH, then a Cox
model adjusted for age, sex and stage.

| comparison | n | result | p |
|---|---:|---|---:|
| UGDH high vs low, log-rank | 248 vs 249 | median OS 49.3 vs 49.3 months | **0.97** |
| UXS1 high vs low, log-rank | 248 vs 249 | median OS 49.1 vs 52.6 months | 0.61 |
| UGDH high, Cox adjusted | 485 (177 deaths) | HR **0.90** (0.67-1.23) | **0.52** |
| log2 UGDH per doubling, adjusted | 485 | HR **1.07** (0.96-1.20) | **0.23** |
| high UGDH and low UXS1 vs rest | 123 vs 374 | median OS 47.8 vs 49.3 months | 0.18 |
| stage III/IV, adjusted | 485 | HR 2.46-2.56 | < 0.0001 |

Two things make this a real negative rather than a failure to detect.

1. **The positive control works.** The same code finds the stage effect at
   chi2 = 40.4, p = 2e-10, and the Cox model puts stage at HR 2.56. A broken
   survival routine would not do that.
2. **The power is adequate.** With 177 events, the confidence interval on
   UGDH-high excludes any hazard ratio above 1.23. A clinically meaningful
   prognostic effect is ruled out, not merely missed.

A third observation is worth recording: UGDH and UXS1 expression are
uncorrelated across these tumours (Spearman -0.002). The paper's model implies
co-ordinated glucuronate flux, and at the transcript level it is not there. The
paper measured phospho-UGDH protein rather than transcript, so this does not
refute them, but it does not support them either.

### One more defence: protein, not mRNA

The fair objection to all of the above is that the paper measured phospho-UGDH
protein, and mRNA is a poor proxy for a post-translationally regulated enzyme.
That objection is testable, so it was tested.

CPTAC LUAD (Cell 2020), the same tumours assayed by mass spectrometry, via
cBioPortal. `cptac_protein.py`.

| comparison | n | Spearman rho | p |
|---|---:|---:|---:|
| UGDH protein vs UXS1 protein | 110 | **+0.074** | 0.44 |
| UGDH mRNA vs UXS1 mRNA, same samples | 110 | +0.017 | 0.86 |
| UGDH mRNA vs UGDH protein (data sanity check) | 110 | **+0.881** | < 0.0001 |
| UGDH protein, stage I/II vs III/IV | 63 vs 13 | medians -0.451 vs -0.915 | 0.54 |

The third row is what makes the first row mean something. In this cohort mRNA and
protein for the same gene agree at rho 0.881, so the measurements are good and the
tumours are the same ones. In that same data, UGDH and UXS1 do not co-vary at
either level.

So the protein-level defence fails. Co-regulation of UGDH and UXS1 is a property
of the cell-line dependency data (pass 9) and not of tumours at the RNA or
protein level.

**The site itself, at last.** The paragraph above first said p-UGDH(S476) was
untestable. That was a wrong reading of an API: cBioPortal exposes per-site ids,
and `generic-assay-meta` lists UGDH_S476s among 41,188 phospho entities in this
same cohort. `cptac_phospho.py`:

| comparison | n | rho | p |
|---|---:|---:|---:|
| p-S476 vs total UGDH protein | 110 | +0.553 | 3.8e-10 |
| p-S476 vs UXS1 protein | 110 | -0.031 | 0.75 |
| p-S476 / total UGDH vs UXS1 protein | 110 | +0.205 | 0.032 |
| p-S476 by stage, III/IV vs I/II | 63 vs 13 | medians +0.069 vs -0.370 | 0.90 |

The first row is the caveat that matters: the phospho readout is partly an
abundance readout, so it must be normalised. Normalised, the relation to UXS1 is
+0.205 at a nominal p of 0.032, which is 0.096 after correcting for the three
tests in this block. The direction is the one the mechanism predicts. The effect
is too small to call it support.

### The combination claim is not testable with public drug data

The paper's headline is synergy: UXS1 loss plus metformin. Three things stop that
being checkable from public datasets, in increasing order of importance.

1. **DepMap's PRISM data is behind a bot check.** `depmap.org` returns a
   verification page to every programmatic request. The file list is readable
   (`api/no-captcha/download/files`), the files are not.
2. **Metformin is not in GDSC.** The release 8.5 compound list contains 621
   compounds and none is metformin; GDSC screens oncology drugs.
3. **PRISM could not answer it anyway.** PRISM is single-agent, and the claim is
   a combination. Metformin's AMPK and metabolic effects need 0.1 to 10 mM;
   PRISM screens at low micromolar. A null in PRISM would say nothing about the
   paper's experiment.

So the honest status of the combination claim is: **untested, and not testable
with the data that exist.** The experiment that tests it is the one the paper
already ran — UXS1-knockout versus wild-type cells across a metformin dose
response — and reproducing it needs cells, not bioinformatics.

### Verdict, revised

Claim A splits in two, and they get different answers:

- **As a dependency, in cell lines: supported, and specifically so.** 55 percent
  of LUAD lines cross the threshold, UGDH expression predicts it at rho -0.591,
  and no gene in a 593-gene null panel comes close.
- **As a prognostic marker in patients: not supported.** No survival difference,
  in the direction claimed or otherwise, with enough power to exclude one, and
  no co-regulation with UXS1 at either mRNA or protein level in tumours.

Dependency and prognosis are different claims. A gene can be necessary for a
cancer cell to survive and still not mark a worse outcome in a cohort, and that
is what the data say here.

---

## 2. Claim B, checked against the paper

Source: Sui et al., *Advanced Science* 2026, "Targeting UXS1-dependent glucuronate
detoxification potentiates metformin's anti-tumour efficacy in lung
adenocarcinoma" (PMC13336104).

### What the screen actually was

From Methods 4.7, verbatim in substance:

1. Receptor 4GLL, UDP-glucuronic acid site, prepared in Schrödinger.
2. Library: TargetMol, 17,676 compounds, LigPrep, up to 32 conformers each.
3. Glide SP, keep top 30%, then Glide XP, keep top 30%.
4. MM/GBSA on the XP survivors.
5. PLIF filter, thresholds MM/GBSA < −40 kcal/mol **and** XP < −6 kcal/mol → 430
   compounds.
6. Cluster at 70% similarity → 183 clusters → one representative each.
7. Visual inspection → **126 compounds**.
8. High-content screening of those 126, at 10 µM, in cells, scored by synergy
   with metformin → **plantainoside**.

### The problem is step 8

Steps 1 through 7 are docking. Step 8 is cell viability. **At no point in the
funnel is UXS1 enzyme activity measured.**

This is not a detail of presentation. It means the compound chosen from 17,676
was chosen by whether it kills cells alongside metformin, and then described as
the compound that "can most effectively target UXS1". The docking produced 126
candidates; the cells picked one; nothing measured the enzyme.

### The methods contain no enzyme assay

23 numbered method sections. In the text we could retrieve, there is no purified
enzyme assay, no IC50 against recombinant UXS1, and no binding measurement
(no SPR, ITC, MST, DSF or thermal shift). The UDPGA and UDP-xylose measurements
that do appear are cell and tissue metabolomics (4.5, 4.9, 4.23), which report
pool sizes, not enzyme rates.

Three sections (4.1, 4.3, 4.9) were not retrievable in our extracts. Their
numbering is consistent with reagents, metabolomics and compound handling. We
cannot rule out an enzyme assay there, and we are not claiming there is none —
but the screening funnel above does not use one, and no IC50 is reported
anywhere in the results or the abstract.

### The UGDH-knockout rescue does not prove target engagement

The paper's strongest functional argument is that UGDH-knockout cells resist
plantainoside, so the toxicity needs UDPGA flux. That is a real experiment and a
real result. It shows the compound's toxicity depends on the UDPGA pool being fed.

It does not show the compound touches UXS1. Any protein whose inhibition becomes
lethal only when UDPGA is high satisfies the same test, and UDPGA is the donor
substrate for the whole glycosyltransferase family. The rescue is consistent with
UXS1 inhibition. It is also consistent with several other mechanisms.

### Compound identity is not specified

The paper says "plantainoside" and never assigns a letter. Plantainosides A
through F exist. This project docked **plantainoside D** (CAS 147331-98-4),
which is the one commercially sold and the one that appears in docking libraries.
That is an assumption, it was flagged as one from the start, and the paper does
not resolve it.

### What is independently known about plantainoside D

- ACE inhibition, IC50 **2.17 mM**. That is not inhibition, that is no inhibition.
- PKCα inhibition, IC50 **14.8 µM**, from supplier datasheets.
- RDKit structural alerts: **PAINS catechol_A(92)**, plus Brenk **catechol** and
  **Michael acceptor**. It is a bis-catechol with a caffeoyl ester — the exact
  chemotype that produces thiol-reactive, redox-cycling, aggregation-driven false
  positives. See `dock/chem_alerts.txt`.
- No prior literature reporting it as a UXS1 inhibitor. The 2026 paper itself
  states that "a compound specifically targeting UXS1 is currently unreported",
  which is accurate about the field and also means plantainoside has no
  independent confirmation.

---

## 3. How this lines up with our own results

Three separate lines of our work pointed the same way before this audit, and they
now have a mechanism:

| check | result |
|---|---|
| docking, derived box, UDP site | plantainoside D −10.00, behind NAD (−11.25) and barely ahead of UDP (−9.77) |
| MM/GBSA, single site | −74.5 kcal/mol, 81.6 behind UDP, same band as inert drugs |
| library screen | does not stand out from 794 natural products; 4.8% of them beat UDP |
| structural alerts | only PAINS-flagged compound in the set |

None of that is proof of inactivity. It is consistent with a compound that looks
good to a docking function because it is large, flat, polyphenolic and greasy,
and that would look good to any cell assay because catechols do.

---

## 4. What would settle it

One plate, one enzyme, one readout. That is the whole of `ASSAY-BRIEF.md`.

If plantainoside D inhibits recombinant UXS1 with an IC50 below 100 µM in the
presence of 0.01% Triton X-100 and 1 mM DTT, the paper is right and our docking
was wrong in an interesting way. If it does not, then a 2026 *Advanced Science*
paper's central chemical claim is a docking artifact, and the target is still
open.

Either outcome is worth knowing, and only one experiment distinguishes them.

---

## 5. What this changes in the project

1. **The target thesis stands.** UXS1 is a genuine, LUAD-enriched, moderate
   dependency with no clinical inhibitor. That is still a good reason to work on
   it.
2. **The published inhibitor does not stand on its own.** Plantainoside D is now
   a literature claim to be tested, not a lead to be optimized.
3. **The biomarker is a cell-line result, not a clinical one.** UGDH expression
   predicts UXS1 dependency at rho -0.591 in LUAD lines, and survives a 593-gene
   null panel in which no other gene comes close. But it does not translate: in
   TCGA LUAD, UGDH-high patients have HR 0.90 (0.67-1.23, p 0.52) adjusted for
   stage, against stage's HR 2.56. The dependency is real; the prognosis claim is
   not. Do not use UGDH expression to select patients on the basis of this work.
4. **The docking pipeline should not be used to choose compounds for this
   target.** Passes 1 through 8 measured why.

---

## Files

All paths below are under `dock/`.

`depmap_fetch.sh`, `depmap_strip.py`, `depmap_audit.py`, `depmap_audit.txt`,
`depmap_expr.py`, `depmap_biomarker.py`, `depmap_biomarker.txt`,
`depmap_null.py`, `depmap_null_audit.py`, `depmap_null_audit.txt`,
`tcga_fetch.py`, `tcga_survival.py`, `tcga_survival.txt`,
`depmap/uxs1_gene_effect.csv`, `depmap/luad_gene_means.csv`,
`depmap/expr_subset.csv`, `depmap/null_matrix.csv`, `depmap/Model.csv`,
`tcga/expr.csv`, `tcga/clinical.csv`, `chem_alerts.py`, `chem_alerts.txt`.

Related: `FEP-PLAN.md` (what a real free-energy calculation would cost),
`OUTREACH.md` (the three letters that would get the assay run),
`ASSAY-BRIEF.md` (the protocol).

---

## Is there an inhibitor already? Checked 13 December 2026

The project's premise is that no compound inhibits human UXS1 with enzyme-level
evidence. That premise is load-bearing, so it was tested against the literature
rather than assumed. Six papers are the whole of what turns up.

| paper | what it adds | inhibitor? |
|---|---|---|
| Eixelsberger et al., *JBC* 2012, "Structure and Mechanism of Human UDP-xylose Synthase" | 1.26 Å structure, catalytic mechanism; explicitly says the structure is for future "design of small-molecule effectors or inhibitors" | no |
| Gebru et al., *Cancer Res* 2025;85:4806 | KEAP1–NRF2–UGDH–UXS1 dependency in lung cancer; the mechanism this repository's biomarker follows | no |
| Nature 2025, "A missing enzyme-rescue metabolite as cause of a rare skeletal dysplasia" (s41586-025-09397-x) | TGDS makes a UDP-4-keto sugar that reactivates UXS1's NAD+; mechanism, not pharmacology | no |
| FEBS Letters 2026, Ile181Asn hUXS1 (Nidetzky group) | variant loses activity through instability, melting point 48.2 → 35.2 °C | no |
| Sui et al., *Adv Sci* 2026, "Targeting UXS1-Dependent Glucuronate Detoxification Potentiates Metformin's Anti-Tumor Efficacy in Lung Adenocarcinoma" (DOI 10.1002/advs.202510542) | **the paper under audit**: virtual screen names plantainoside as a UXS1-targeting agent, synergy in cells, organoids, xenografts | docking + viability, **no IC50** |
| 2011, UDP-2F-glucuronic acid | a fluoro substrate analogue that inhibits *plant* UDP-apiose/UDP-xylose synthase | substrate analogue, plant enzyme |

**Verdict.** No inhibitor of human UXS1 with a measured IC50 was found. The only
enzyme-level inhibition in the literature is a substrate analogue against a plant
enzyme. Two structural papers say inhibitors are a future goal, which is the
opposite of an existing one.

**Caveat.** Absence of evidence in six searches is not proof of absence. Industry
programmes do not publish negative results, and a compound could exist in a patent
or a thesis. That is exactly why the outreach email asks the question directly.

**One correction owed.** Earlier documents in this repository called the 2026
paper "a 2026 paper" without naming it. It is Sui et al., *Advanced Science*
2026, DOI 10.1002/advs.202510542. Naming it is the difference between an audit and
an accusation.
