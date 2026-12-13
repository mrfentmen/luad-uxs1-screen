# Two pages: is plantainoside an inhibitor of UXS1?

## The claim

Sui et al., *Advanced Science* 2026 (DOI 10.1002/advs.202510542), "Targeting
UXS1-Dependent Glucuronate Detoxification Potentiates Metformin's Anti-Tumor
Efficacy in Lung Adenocarcinoma", report that a natural product found by virtual
screening binds UXS1 and makes lung adenocarcinoma cells and tumours more
sensitive to metformin.

## What the paper measured

1. A virtual screen of a compound library against a UXS1 structure.
2. Docking poses for the named compound.
3. Cell viability, synergy, organoid and xenograft growth with compound plus
   metformin.

## What the paper did not measure

**Enzyme activity.** No IC50, no kcat, no binding affinity against recombinant
UXS1 appears in the paper. The compound is described as "UXS1-targeting" on the
strength of docking, and docking alone cannot establish that a molecule inhibits an
enzyme — a pose is a hypothesis, not a measurement.

The distinction matters. A viability effect with metformin can arise from hundreds
of mechanisms that have nothing to do with UXS1: off-target toxicity, altered
nucleotide pools, metformin uptake, or the compound precipitating in the well. Only
an enzyme assay separates "inhibits UXS1" from "kills cells alongside metformin".

## What was checked here, independently

Six sources account for the published work on this enzyme:

| source | finding | inhibitor? |
|---|---|---|
| Eixelsberger et al., *JBC* 2012 | 1.26 Å human UXS1 structure and mechanism; inhibitors named as future work | no |
| Gebru et al., *Cancer Res* 2025;85:4806 | KEAP1–NRF2–UGDH–UXS1 dependency in lung cancer | no |
| *Nature* 2025 (s41586-025-09397-x) | TGDS makes a metabolite that reactivates UXS1 | no |
| FEBS Letters 2026 (Nidetzky group) | Ile181Asn variant loses activity through instability | no |
| Sui et al., *Adv Sci* 2026 | docking, synergy, xenografts | **no IC50** |
| UDP-2F-glucuronic acid, 2011 | fluoro substrate analogue inhibits the *plant* enzyme | substrate analogue |

No IC50 against recombinant human UXS1 has been published for any compound. The
only enzyme-level inhibition in the literature is a substrate analogue against a
plant enzyme.

## What this audit does not prove

- It does not show the compound is inactive. That requires the assay.
- It does not accuse the authors of anything. Docking-first papers are normal, and
  a viability result can be real even if the mechanism is wrong.
- Absence of a published IC50 is not proof that none exists. Industrial programmes
  do not publish negatives, and the compound may be described in a patent.

## The one experiment that settles it

Recombinant human UXS1, the coupled HPLC assay (50 mM KPi pH 8.0, 5 mM UDP-GlcA,
0.5 mM NAD+, UDP-xylose read at 262 nm), ten compound concentrations from 0.1 nM to
100 µM.

Controls that decide whether a result means anything:

1. **UDP** — known weak inhibitor, 29% activity remaining.
2. **NADH** — 34% remaining. If both behave, detection works.
3. **Detergent counter-screen** (0.01% Triton X-100) — a bis-catechol that shifts
   more than 3-fold is an aggregator, not an inhibitor.
4. **Thiol pre-incubation** — a catechol that is abolished by 1 mM DTT or cysteine
   is reacting covalently and non-specifically.

**Decision rule, stated before the run:** IC50 < 10 µM, stable across detergent,
not abolished by thiol, and the result is worth following. Anything else is
reported as a negative and the compound is retired.

## Why this is worth a letter

The compound has two structural liabilities that make a false positive likely: a
catechol (PAINS catechol_A, 92 hits in the standard set) and a Michael acceptor.
Those are reasons to expect failure, not proof of it, which is exactly why the
assay decides and the argument does not.

Cost of the decisive experiment is roughly $300 for the compound plus the enzyme,
which an academic group that already expresses hUXS1 removes almost entirely.

## Bottom line

A compound named as a UXS1 inhibitor has no enzyme-level evidence behind it, and
the only assay that would supply that evidence has not been run. That is a
one-plate gap, not a research programme.
