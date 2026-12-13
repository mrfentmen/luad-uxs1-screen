# The short version

*A plain-language summary. The full work is in `MANUSCRIPT.pdf`.*

## What this is

Lung adenocarcinoma is the most common kind of lung cancer. A 2026 paper said a
protein called UXS1 is a good drug target for it, and that a plant extract called
a plantainoside blocks that protein.

We tried to check both claims using only public data and computer simulations.
No lab work. This is what we found.

**We did not find a cure. We found out which parts of the claim hold up, and which
do not.**

## What held up

- **UXS1 really is something lung cancer cells need.** In 53 lung cancer cell
  lines, 29 are badly hurt when UXS1 is removed. Normal cells shrug it off.
- **A marker predicts which ones.** The protein UGDH makes the chemical that UXS1
  cleans up. Cells with a lot of UGDH depend on UXS1 much more: the top third
  score −0.98, the bottom third −0.39. That is a big gap, it survives shuffled
  controls, and it held again when the same data was rescored in a newer release.
- **The same pattern shows up in bile-duct cancer.** Of 25 cancer types tested,
  only lung and bile-duct cancer survived correction for multiple testing. That
  second one rests on 22 cell lines and needs a second cohort before anyone
  treats it as real.
- **That is a way to pick patients.** Not "all lung cancer" — but a subgroup you
  can identify with an existing lab test.

## What did not hold up

- **The plant compound has never been tested against the actual enzyme.** The
  paper that reported it did docking, then tested whether cancer cells died. No
  test showed it binds or blocks UXS1. It also carries the classic warning marks
  of a compound that hits many things at once rather than one target.
- **"High UGDH means worse survival" does not reproduce.** In 497 patient tumours,
  high UGDH showed no survival difference at all (hazard ratio 0.90, and the data
  were strong enough to rule out anything above 1.23).
- **"Lung cancer specifically needs UXS1" is weak on its own.** Lung is at or near
  the top of 25 cancer types, but breast and ovarian cancer sit within 0.06 of it.
- **Copy number is not a usable test.** UGDH copy number says nothing about who
  depends on UXS1 (correlation −0.05). The marker has to be expression, not a DNA
  test.
- **KEAP1 mutation is a narrower cut.** The published mechanism says KEAP1 loss is
  what raises UGDH. It does raise UGDH here, but 11 of the 17 UGDH-high lines are
  KEAP1-normal and still dependent — selecting on KEAP1 would miss two thirds of
  the group.

## What went wrong on the way, and why it matters

We spent weeks docking 5,000 drug molecules against the enzyme and produced a
list of promising hits. The list was worthless, and there were five separate
reasons — each of which looked like progress at the time:

1. The search box was too small to hold the molecule it was being compared
   against, so the comparison was stacked.
2. The number of survivors simply tracked how big the box was.
3. Some comparisons mixed different binding sites in one table.
4. A plausible story ("our compound library is wrong") survived a week and died
   in one afternoon once we added a random-sample control.
5. A big number dominated our reporting for two passes. It turned out to measure
   electric charge, not binding strength.

Every one of those was caught by asking "what would a fake result score?" rather
than "what did our best hit score?".

## What would settle the rest

- **One plate, one enzyme.** A lab with the enzyme and the compound can answer the
  inhibitor question in a week. We costed it: see `ASSAY-BRIEF.md`.
- **A proper free-energy calculation**, roughly $400–$1,700. Needs a Linux GPU
  machine, which this laptop is not. See `FEP-PLAN.md`.

## The honest one-liner

The target is real in a subset of patients. The drug is unproven. And the search
that was supposed to find a drug could not have found one — we know that now
because we checked it against its own controls instead of trusting the top of the
list.
