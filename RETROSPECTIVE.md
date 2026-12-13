# Retrospective

What this project got right, what it got wrong, and the rules I would keep.

Written after the fact, from `RESULTS.md` and `CORRECTIONS.md`, not from memory.

## The scoreboard

Three claims were on the table. One survived, narrowly; one was refuted; one is
still untested.

| claim | verdict | evidence |
|---|---|---|
| UXS1 is a lung adenocarcinoma (LUAD) dependency | **narrowed**: true in UGDH-high LUAD (rho -0.591, 55% of LUAD lines cross the threshold), marginal lineage-wide (p = 0.067) | DepMap 24Q4 and 26Q3 |
| UGDH expression selects those patients for treatment | **refuted** | TCGA HR 0.90, p = 0.52, power to exclude HR > 1.23 |
| Plantainoside is a UXS1 inhibitor | **unverified**, no enzyme assay published | literature audit, `EVIDENCE-AUDIT.md` |

The docking campaign produced no lead, and that is a result rather than a failure
to report: it produced five named ways for a screen to look successful.

## What worked

**Controls were treated as results.** The decoy set (UDP beat 36/36 matched
decoys, p = 0.027), the random-drug arm (5.7% versus natural products' 4.8%), the
label-shuffle null, the stage positive control in the survival analysis, and the
mRNA-protein sanity check at rho 0.881 each did more work than the thing they
controlled. Four of the five docking errors were caught by asking what the control
would score.

**Numbers were asserted, not remembered.** `code/ci_assert.py` re-derives 17
published values on every push. Drift becomes a red build instead of a table
nobody re-reads.

**Retractions were kept in place.** `RESULTS-DOCKING.md` carries all nine passes
with the wrong conclusions still visible. A reader can see what was believed and
what killed it, which is the only reason the failure section of the manuscript is
credible.

**The negative was finished.** The survival test had power to exclude a meaningful
effect, and the paper says so with the number. A negative without a power
statement is a shrug.

## What went wrong

**Seven passes fixed the search when the problem was geometry.** The box could not
contain NAD. Nothing in the pipeline warned, and nobody measured the reference
ligand's own pose until pass 8. The lesson is not "check the box"; it is that a
pipeline optimising candidates will never report that its controls are broken.

**A 51-88 kcal/mol margin was quoted for two passes without asking what it was
made of.** It was a dianion's electrostatics. One geometry check with no force
field dissolved it.

**Labels were trusted more than they were checked.** CCOV (clear cell ovarian
cancer) was called colorectal for weeks. The number was right, the label was wrong, and only reading the output
against the model table caught it. This is the class of error no test can catch,
because the test would have to know the answer.

**The headline outran the data and was fixed last.** "UXS1 is a LUAD dependency"
at p = 0.067 became "a dependency in UGDH-high LUAD" at p = 0.001. The correction
that changed the conclusion of the paper was a wording fix, not an analysis fix.

**The source paper was unnamed in early drafts.** An audit of an unnamed paper is
an accusation. Naming it cost one line and should have come first.

**Two scripts printed the wrong label for a right number.** The PAAD (pancreatic) null printed
a gene name where the gene count belonged; the copy-number split put 30 + 29 lines
into two groups of 40 because absolute copy number is discrete. Both were caught
by reading the output before quoting it, which is the only defence that worked
consistently.

## Rules I would keep

1. Print the control's score before the candidate's.
2. A number you cannot explain is not a result, however large.
3. Never compare binding energies across a charge difference.
4. Check every disease code against the table that defines it.
5. Assert every published number in CI on every push.
6. Name the source paper in the first draft.
7. Read a script's output before it goes into a document.
8. State the power of a negative, or it is not a negative.

## What is still unknown

- Whether plantainoside D inhibits UXS1 at all. One plate would settle it; the
  protocol is in `ASSAY-BRIEF.md` and no lab has run it.
- Whether UXS1 knockdown kills UGDH-high LUAD cells. That is the paper's own
  experiment; ATCC would not sell the lines to an individual.
- Whether the cholangiocarcinoma signal is real. It replicates across releases
  but not across cohorts, and no second cohort with expression exists publicly.
- Whether any of the docked drugs bind. That needs absolute free energies on a
  Linux GPU, priced in `FEP-PLAN.md`.

## The one-line version

The project's most useful output is not the target. It is the demonstration that
five ordinary mistakes each produced a table that looked like progress, and that
the controls — not the candidates — are what told them apart.
