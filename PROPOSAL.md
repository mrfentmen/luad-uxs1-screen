# One page: a request to test one compound against one enzyme

**The ask.** Run a single enzyme inhibition assay on human UXS1 with plantainoside
D, and if it inhibits, confirm that the effect is not generic.

**Why it is worth a plate.** Sui et al. (*Advanced Science* 2026, DOI
10.1002/advs.202510542) report plantainoside as a specific UXS1 inhibitor that
sensitises lung adenocarcinoma to metformin. Their evidence for the compound is
docking plus cell viability. No step measures the enzyme. A check of the
literature (EVIDENCE-AUDIT.md) found no IC50 against recombinant human UXS1 for any
compound; the only enzyme-level inhibitor is a substrate analogue against a plant
enzyme. UXS1 has no approved drug and no clinical candidate.

**What we already know, so the lab does not repeat it.** In public data, UXS1
dependency in LUAD is real and concentrated: 29 of 53 cell lines cross the
dependency threshold, and the UGDH-high third of lines is far more dependent than
the low third (−0.98 versus −0.39, p = 0.001). That is a patient-selection
hypothesis, not evidence about any compound.

## Experiment 1 — enzyme inhibition (primary)

Measure UXS1 activity by the published coupled assay, with and without compound.

| item | value |
|---|---|
| buffer | 50 mM KPi pH 8.0, 5 mM UDP-GlcA, 0.5 mM NAD+ |
| quench | 80% methanol |
| separation | C18, then 40 mM TBAB + 20 mM phosphate pH 5.9 |
| detection | UV 262 nm |
| readout | UDP-xylose peak, % of no-compound control |
| compound range | 10-point, 0.1 nM to 100 µM, plus a no-DMSO control |

**Controls that decide whether the result means anything**

1. **UDP as a weak positive control** — the published assay gives 29% activity
   remaining, so a plate where UDP does nothing has failed before the compound is
   read.
2. **NADH as a second control** — 34% remaining; if both behave, the detection is
   sound.
3. **No-enzyme blank** and **no-substrate blank**.
4. **Detergent counter-screen** (0.01% Triton X-100). Plantainoside D is a
   bis-catechol; if the IC50 shifts more than 3-fold with detergent, the inhibition
   is colloidal aggregation and the compound is dead as a tool.
5. **Cysteine pre-incubation** — catechols react with thiols. If 1 mM DTT or
   cysteine abolishes the effect, it is covalent and non-specific until proven
   otherwise.

**Decision rule, agreed in advance.** Inhibitory with IC50 < 10 µM, stable across
detergent, and not abolished by thiol: worth a follow-up. Anything else: report it
and stop. A negative is a publishable result here because it retires a compound
other groups may otherwise spend months on.

## Experiment 2 — does the dependency live where we say? (secondary, optional)

Knock down UXS1 (siRNA, two sequences) in two UGDH-high and two UGDH-low LUAD
lines; read viability at 96 h. Prediction: UGDH-high lines lose viability, UGDH-low
do not, matching the DepMap split (−0.98 vs −0.39). This is the patient-selection
claim and it is independent of the compound.

## Materials and cost

| item | supplier / note | cost |
|---|---|---|
| plantainoside D, 5 mg | TargetMol T5796 | $298 |
| recombinant human UXS1, 20 µg | commercial; the expensive reagent | ~$1,249 |
| UDP-GlcA, NAD+, UDP standard | standard suppliers | < $150 |
| plate time | one person, one week | — |

If the lab expresses its own UXS1, the dominant cost disappears; that is the main
reason this is a request to an academic group rather than to a CRO. A CRO quote
would be several multiples of the reagent cost.

## What we can provide

- The analysis behind the patient-selection claim, with every number and its
  control (`RESULTS.md`, `MANUSCRIPT.pdf`).
- The compound's liabilities in writing before the plate is run
  (`EVIDENCE-AUDIT.md` §claim B): PAINS catechol_A(92), Brenk catechol, Michael
  acceptor.
- The full assay protocol as extracted from the source paper, so nobody has to
  rebuild it from a methods section.

## What we cannot provide

Cells, enzyme, or bench time. This project is computation only and says so
everywhere. If the assay is run, the result decides — including a null.
