# Why the docking screen failed

Plain words, no jargon. One page.

## The short answer

We pointed a standard docking program at a protein and asked it to find drugs that
fit. It found candidates every time. Every candidate was an artifact. The search
worked; the way we scored it did not.

## What docking is

Docking is a guess. You give a program a protein and a small molecule, and it
searches for a shape where the molecule sits snugly in a pocket. It returns a
score. A lower score means "fits better".

The score is not measured. It is calculated from a simple model of forces. It is
right often enough to be useful and wrong often enough to waste a year.

## The five failures

**1. The box was too small to hold the control.**

The program only searches inside a box you draw. Ours was 15 Å. The molecule the
protein actually binds — NAD — is 16.8 Å long. It physically could not lie down in
the box. We were scoring it in a pose it can never adopt, then comparing our
candidates to that broken score. Nothing in the program said a word.

**2. We counted candidates instead of asking what made them.**

25 hits in the first box. 3 at 18 Å. 2 with a box measured from the crystal
structure. The count did not track the chemistry; it tracked the volume of the
box. A wider box lets more wrong shapes fit.

**3. We compared three different pockets in one table.**

Some compounds were docked at the substrate site, some at another pocket. Scores
from different pockets are not on the same scale. Ranking them together is like
ranking runners and swimmers by time.

**4. We believed a story before testing it.**

The hits were mostly drugs that resemble nucleotides, and there are few of those
in a drug library. So we said: the library is wrong, a natural-product library
will do better. It took a week to build that library and one afternoon to kill the
idea. Natural products hit at 4.8%, random drugs at 5.7%. The 20% hit rate that
made the story feel true came from 300 molecules that had already passed a screen.

**5. We quoted a number we never examined.**

The best compounds scored 51 to 88 kcal/mol worse than the natural substrate. We
treated that as proof the drugs bound weakly. It was not.

The substrate carries two negative charges. In the pocket it makes four salt
bridges to arginine residues. The scoring method charges a molecule again for
burying charge. So a neutral drug is compared to a dianion and loses by tens of
kcal/mol for reasons that have nothing to do with fit.

An 88 kcal/mol gap would mean the substrate binds about 10^64 times better. Its
real affinity is micromolar. The number was never an affinity.

## What actually settled it

One check with no force field at all: where are the atoms?

Every ligand — all five drugs, the natural product, NAD, the substrate itself —
sits inside the same 19-residue pocket, 97 to 100% buried, touching 79 to 100% of
the residues the substrate touches. The search had done its job. The scoring was
the problem, and no amount of extra search passes could fix it.

Seven of nine passes were spent improving the search. The answer was in the
coordinates the whole time.

## What we would do differently

1. Check that the reference ligand can adopt its crystal pose before screening
   anything.
2. Report the control's score next to the candidate's, every time.
3. Never compare binding energies across a charge difference.
4. Test a plausible story against a random control before spending a week on it.
5. Ask where the atoms are before asking why the score is good.

## What survived

Not a drug. The controls: a property-matched decoy set that the substrate beat
36 of 36 (p = 0.027), the library comparison that killed the library story, the
pre-selection effect, and the box-volume effect. Those are small, checkable
results about how the pipeline fails, and they are worth more than the hit list
they replaced.

The target work elsewhere in this repository is separate and does survive, in a
narrower form than the literature claims: see `SUMMARY.md`.
