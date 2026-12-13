# Why the docking screen failed

Plain words. Five minutes.

## The short answer

We pointed a standard docking program at a real protein and asked it to find drugs
that fit. It found candidates every time. Every candidate was an artifact. The
search worked; the scoring did not.

## What docking is

Give a program a protein and a small molecule. It searches for a shape that fits a
pocket and returns a score; lower means better. The score is calculated from a
simple model of forces, not measured. It is right often enough to be useful and
wrong often enough to waste a year.

## The five failures

**1. The box was too small for its own control.** The program only searches inside
a box you draw. Ours was 15 Å; the molecule the protein actually binds, NAD, is
16.8 Å long. It could not lie down. We scored it in a pose it can never adopt, then
compared our candidates to that broken score. No warning was emitted.

**2. We counted candidates instead of asking why.** 25 hits in the first box, 3 at
18 Å, 2 with a box measured from the crystal. The count tracked the volume of the
box, not the chemistry.

**3. We compared three pockets in one table.** Scores from different pockets are
not on the same scale. Ranking them together is ranking runners against swimmers.

**4. We believed a story before testing it.** "The library is wrong, natural
products will do better" took a week to build and one afternoon to kill: 4.8%
versus 5.7% for random drugs. The 20% hit rate that made the story feel true came
from 300 molecules that had already survived a screen.

**5. We quoted a number we never examined.** The best compounds scored 51 to 88
kcal/mol worse than the substrate, and we read that as weak binding. The substrate
is a dianion making four arginine salt bridges, and the method charges a molecule
again for burying charge. An 88 kcal/mol gap implies 10^64 in affinity; the real
Km is micromolar. The number was never an affinity.

## What settled it

One check, no force field: where are the atoms? Every ligand — drugs, natural
product, NAD, the substrate — sits in the same 19-residue pocket, 97 to 100%
buried, touching 79 to 100% of the residues the substrate touches.

Seven of nine passes were spent improving the search. The answer was in the
coordinates the whole time.

## What survived

Not a drug. The controls: the substrate beat 36/36 property-matched decoys
(p = 0.027), the library comparison killed the library story, pre-selection
explained the hit rate, and the candidate count tracked box volume. Small,
checkable results about how the pipeline fails — worth more than the hit list they
replaced.

The target work is separate and survives in a narrower form: see `SUMMARY.md`.
