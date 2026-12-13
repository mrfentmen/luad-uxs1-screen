# Lab brief: does anything we found actually inhibit UXS1?

One page. Written to be handed to a lab. Every price below was read from a
supplier page; nothing is estimated from memory. Costs are USD and were current
when this was written (2026-12-13).

## The question this answers

Three computational rounds produced a shortlist of approved drugs whose docking
scores beat the true ligand's score. Docking is not evidence. This assay is. It
measures whether UXS1 still makes UDP-xylose when a compound is present.

The primary compound is **dabrafenib**, the only shortlist member that held one
pose across both receptor conformations and cleared the flexible-receptor
calibration. The secondary compound is **plantainoside D**, the published UXS1
hit from a 2026 virtual screen, which acts as the assay's own positive control.

## Reagents, with real catalogue numbers and prices

| item | supplier / code | pack | price |
|---|---|---|---|
| Recombinant human UXS1, full length | Creative Biolabs **MPC3547K** (HEK293, full length) | quote | on request |
| Recombinant human UXS1, alternate | Boster Bio **PROTQ8NBZ7** | 20 ug | **$1249** |
| UDP-glucuronic acid trisodium (substrate) | TargetMol **T19595** | 5 mg / 25 mg / 50 mg | **$32 / $91 / $167** |
| UDP-glucuronic acid trisodium (alternate) | Sigma **U6751** | 25 mg | **$118** |
| UDP-glucuronic acid sodium (cheapest small pack) | Cayman **20674** | 5 mg | **$28** |
| beta-NAD sodium salt (cofactor) | Sigma **N0632** | 1 g | **$85.40** |
| NADH disodium (known inhibitor, control) | Thermo **J61638.03** | 1 g | **$69.65** |
| Plantainoside D (literature hit) | **TargetMol T5796**, CAS 147331-98-4 | 1 mg / 5 mg | **$122 / $298**, in stock |
| Plantainoside D, alt supplier | MedChemExpress **HY-N5063** | 1 mg | check locally |
| Plantainoside D, alt supplier | BOC Sciences **B0005-053418** | 5 mg | **$939** (3x TargetMol) |
| Dabrafenib (shortlist compound) | any approved-drug supplier | 10 mg | check locally |
| Potassium phosphate, methanol, TBAB | general lab stock | | |

Do **not** buy the Cusabio UXS1 constructs (CSB-EP822754HU and relatives). They
are residues 40-145, which is a fragment, not the catalytic domain.

## Reaction and readout

From the published protocol (Li et al., *FEBS Letters* 2026; PNAS 2001):

```
50 mM potassium phosphate pH 8.0
 5 mM UDP-glucuronic acid
 0.5 mM NAD+
 enzyme
 100 uL total, 37 C, 30-60 min
 quench with 80% methanol (v/v), spin 21,000 g for 20 min
 HPLC: C18 (Kinetex 5 um, 250 x 4.6 mm)
 mobile phase 40 mM tetrabutylammonium bromide + 20 mM phosphate pH 5.9
 UV 262 nm, detect UDP-glucuronic acid (substrate) and UDP-xylose (product)
```

The product peak is the signal. UXS1 converts one UDP-GlcA into one UDP-xylose,
so substrate consumed equals product formed.

## The controls that make this trustworthy

1. **No enzyme** — should give zero UDP-xylose.
2. **No inhibitor** — defines 100% activity.
3. **NADH at 1 mM** — the 2001 paper reports it leaves **34% activity**. If this
   control does not drop, the assay is broken, not the compounds.
4. **UDP at 1 mM** — reported to leave **29% activity**. A second known inhibitor,
   independent of NADH.
5. **Boiled enzyme** — should give no product.

Controls 3 and 4 are the reason this assay can be trusted on day one: two cheap,
known inhibitors with published numbers to hit.

## Enzyme amount: do not copy the kinetics paper

The published kinetics used 0.2 mg/mL, which is 26 uM enzyme — far too much for a
screen. For inhibition work use **20-50 nM**.

At 50 nM in 100 uL, one 20 ug vial of a 48 kDa protein (0.417 nmol) supports
**about 80 wells**. That is enough for a 10-point dose response in duplicate for
three compounds plus all controls.

## Reagent arithmetic, so nobody is surprised

- **UDP-GlcA is the cost driver.** 25 mg at MW 646.23 is 38.7 umol. At 5 mM in
  100 uL that is 0.5 umol per well, so 25 mg gives **~77 wells** — about
  **$1.18 per well**.
- **NAD+ is not a constraint.** 1 g is 1,459 umol; 0.05 umol per well means
  tens of thousands of wells.
- **Protein is the second cost.** 20 ug covers ~80 wells, so ~$15 per well at the
  Boster price, or less if Creative Biolabs quotes better.

## Plate plan, first experiment

Three compounds at 10 uM, single point, triplicate: dabrafenib, plantainoside D,
and one neutral control. Plus the five controls above. Total ~24 wells, one HPLC
day, one protein vial.

If any compound gives **≥50% inhibition at 10 uM**, follow with 8-point dose
response, 0.1-100 uM, to get an IC50.

## What each outcome means

| result | meaning | next move |
|---|---|---|
| Plantainoside D inhibits, dabrafenib does not | the literature hit is real, our shortlist is not | drop the shortlist, build analogues around plantainoside |
| Dabrafenib inhibits | first credible UXS1 inhibitor from an approved drug | dose response, then cell work in UGDH-high LUAD (lung adenocarcinoma) |
| Both inhibit | the scoring works and the target is druggable | prioritise dabrafenib, it is already a drug |
| Neither inhibits | docking did not predict this target | stop computational work on UXS1; the scoring function cannot see this pocket |

Any of the four is a real answer. That is the point of running it.

## Blockers, stated honestly

1. **Cell lines.** ATCC will not sell A549 or PC9 to an individual. The enzyme
   assay needs no cells, so it can run first; cell work needs an institution or a
   contract lab.
2. **HPLC access.** The readout needs a C18 column and UV detection. Any
   biochemistry lab has this.
3. **Protein activity.** Confirm the purchased UXS1 is active with control 4
   (UDP inhibition) before spending compound. If the protein arrives dead, no
   result means anything.

## Not covered here

- No binding assay (SPR, ITC, thermal shift) is specified. The enzyme assay gives
  functional inhibition, which is the more useful number, and it is cheaper.
- No cell viability, no organoids, no xenografts. Those come after an IC50 exists.

## Sources

- Assay method: Li et al., *FEBS Letters* 2026 (Ile181Asn hUXS1), PMC13404148.
- Control values: PNAS 2001, UDP-GlcA decarboxylase from *Cryptococcus*, PMC59757.
- Literature hit and its protocol: Sui et al., *Advanced Science* 2026,
  PMC13336104.
- Structure and mechanism: JBC 2012, human UDP-xylose synthase.

## Correction added after the box-size test

Dabrafenib was originally listed here as the primary compound because it cleared
all three docking pockets. That result did not survive a change of search-box
size from 15 A to 18 A: it then clears only one of three pockets. Treat it as a
docking guess, not a candidate.

The brief is unchanged otherwise, and the two-compound design still makes sense,
but plantainoside D is now the better-supported of the two, because it has
published cell-level biology behind it whereas dabrafenib has nothing but a score.

## MM/GBSA update

The force field became available and the poses were rescored. On MM/GBSA
(single trajectory, amber14SB + OBC2, OpenFF ligand) dabrafenib scores
-73.6 kcal/mol against -131.7 for NAD and -118.9 for UDP. It is not competitive.
Plantainoside D scores -107.8, which is where a real but modest inhibitor might
sit. This strengthens the same conclusion the docking reached: the brief's
two-compound design should be run with plantainoside D as the primary and
dabrafenib only as a negative control.

## MM/GBSA correction: the numbers above came from mixed sites

The update above was wrong in a way that matters for this brief. It compared
ligands scored in different pockets. NAD and UDP sat in their own sites and the
drugs sat in the NAD site, so the column was never a comparison.

All seven ligands were re-scored in one site: the UDP site, at the derived box,
with all poses taken from the same docking run.

| ligand | MM/GBSA (kcal/mol) | behind UDP | behind NAD |
|---|---:|---:|---:|
| UDP | -156.05 | - | - |
| NAD | -125.61 | 30.4 | - |
| plantainoside D | -74.49 | 81.6 | 51.1 |
| bictegravir | -68.15 | 87.9 | 57.5 |
| dabrafenib | -66.85 | 89.2 | 58.8 |
| dolutegravir | -55.15 | 100.9 | 70.5 |
| lumacaftor | -51.45 | 104.6 | 74.2 |

What changes for the plate:

1. **Plantainoside D is weaker than the previous section said.** -74.5, not
   -107.8. It no longer sits anywhere a modest inhibitor would sit; it sits in the
   same band as the drugs. Its case is now the published cell biology and nothing
   else.
2. **The two-compound design still stands, for a different reason.** Run it as a
   literature test of plantainoside D plus a negative control, not as a
   confirmatory screen of a computationally supported hit.
3. **Read a null result as expected.** If plantainoside D shows no inhibition,
   that is the result the modelling now predicts, and the retraction of the
   docking-based claim is complete.
4. **Do not quote 82 kcal/mol as a binding-energy difference.** UDP is the native
   substrate docked into its own site, which is the easiest case a scoring
   function sees. The gap is a ranking margin, not thermodynamics.

## Sourcing update: the compound is no longer the expensive part

The table above quoted BOC Sciences at $939 for 5 mg. That is three times the
market price.

| supplier | code | pack | price | purity | stock |
|---|---|---|---:|---|---|
| **TargetMol** | **T5796** | 1 mg | **$122** | 99.97% | in stock, 1-2 days |
| **TargetMol** | **T5796** | 5 mg | **$298** | 99.97% | in stock |
| MedChemExpress | HY-N5063 | 1 mg | ask | 99.15% | listed |
| ChemFaces | CFN93188 | 10 mg | $238 | >=98% | listed |
| BOC Sciences | B0005-053418 | 5 mg | $939 | >98% | listed |

5 mg is 7.8 µmol. A 100 µM reaction in a 100 µL well uses 10 nmol, so 5 mg covers
about 780 wells even before any dilution series. **One 5 mg pack runs the entire
experiment, for $298.**

## Read this before ordering: the compound fails the PAINS filter

`chem_alerts.py` runs the standard RDKit structural-alert catalogs on every
ligand in the set. Output is in `dock/chem_alerts.txt`.

```
plantainosideD  PAINS: catechol_A(92)
                BRENK: catechol, Michael_acceptor_1
bictegravir     no alerts
dolutegravir    no alerts
dabrafenib      no alerts
lumacaftor      no alerts
udp / nad       phosphate alerts only (expected for nucleotides)
```

Plantainoside D is a bis-catechol bearing a caffeoyl ester. That chemotype is the
single most common source of false positives in biochemical assays: it
redox-cycles and generates hydrogen peroxide, it reacts with free thiols, and it
aggregates. It is also, by coincidence, exactly the shape that a scoring function
rewards.

None of this means it is inactive. It means the assay has to be built so that it
cannot fool itself. Five things must be in the plate:

1. **0.01% Triton X-100 in every well.** If the inhibition disappears with
   detergent, it was aggregation.
2. **A thiol-dependence arm.** Run the series with 1 mM DTT and without. The
   Michael acceptor will consume DTT; a compound that only inhibits in the
   absence of thiol is reacting, not binding.
3. **A matched catechol control** at the same concentrations. Caffeic acid is
   cheap and shares the catechol and the enoate without the sugar. If caffeic
   acid inhibits as well as plantainoside D, the result is the catechol.
4. **A compound-only injection.** Plantainoside D has a cinnamoyl chromophore and
   will absorb at the 262 nm the assay reads. Its own peak has to be identified
   and confirmed not to overlap UDP-xylose. Do this before running anything else;
   a diode-array trace of compound alone in buffer settles it in ten minutes.
5. **Pre-incubation and a time course.** Irreversible thiol modification looks
   different from reversible inhibition: it gets worse with pre-incubation and
   does not reverse on dilution.

If the assay cannot include items 1 to 4, the result will not be interpretable
and the plate should not be run.

## Where to run it

Two routes, with different costs and different blockers.

### Route A: an academic group that already has the enzyme

- **Dohoon Kim lab, UMass Chan Medical School.** The origin of the
  UXS1-as-cancer-target idea (Doshi et al., *Nature* 2023). They have the
  knockout lines, the enzyme, and a reason to care whether the 2026 claim holds.
- **Wood lab, University of Georgia.** Works on human UDP-xylose synthase
  mechanism directly. Best placed to run a clean kinetic assay and to say what
  the number means.

An email with `EVIDENCE-AUDIT.md` attached is a stronger approach than a cold
protocol: it offers them a specific, falsifiable result rather than a request for
labour.

### Route B: a contract lab

Commercial assay-development groups that take small custom projects:

| lab | location | note |
|---|---|---|
| BellBrook Labs | Madison, WI | custom enzyme assay development; nucleotide-detection platform |
| BPS Bioscience | San Diego, CA | custom biochemical assay development and screening |
| NorthEast BioLab | US, GLP | explicitly advertises novel targets with no commercial kit |
| Creative Enzymes | US | custom enzyme activity and kinetics |
| Evotec | Hamburg / Abingdon | larger; hit-identification scale |

None of them advertises an HPLC/UV UDP-sugar readout. Expect a feasibility quote
and expect a proposal to switch to a fluorescence-coupled format, which changes
the question being asked. Ask specifically for:

1. IC50 of plantainoside D against recombinant human UXS1, same buffer as the
   published protocol.
2. The same curve for the catechol control.
3. Z' and DMSO tolerance of the final assay.

### The blocker, restated

Cell work needs an institution: ATCC will not sell A549 or PC9 to an individual.
**The enzyme assay does not have that problem.** Recombinant human UXS1 is sold
research-use (Creative Biolabs, Boster Bio), the substrate and cofactor are
catalogue items, and TargetMol sells the compound. A plate reader and an HPLC are
the only instruments needed, and both exist in any university chemistry
department.

So the cheapest real test in this project is a collaboration, not a purchase.
