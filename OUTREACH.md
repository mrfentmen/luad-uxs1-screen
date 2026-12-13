# Outreach: three emails, ready to send

The blocker on the only decisive experiment is not money and not reagents. It is
that nobody in this project has a lab. One email fixes that.

Three letters, in the order they are worth sending. Nothing here is fabricated:
the UGA address and phone were read off the lab's own page, and the UMass contact
is deliberately left as "find it on the lab page" because inventing an email
address is worse than a slower route.

---

## Before you send: what to attach, and what not to claim

**Attach:**

- `EVIDENCE-AUDIT.md` — the reason the email is worth reading.
- `PAPER-UXS1-SCREEN.md` — eight passes, including the failures.
- `ASSAY-BRIEF.md` — shows you have done the protocol homework.

**Do not claim:**

- Do not say you have a lead. You do not. Say you have a reason to test one
  compound and a reason to doubt it.
- Do not say the 2026 paper is wrong. Say you could not find the enzyme
  measurement in it, which is true and checkable, and ask whether one exists.
- Do not overstate the docking. It found the pocket and could not rank. Say that.

**One practical note on cost.** The expensive reagent is the enzyme, not the
compound: recombinant human UXS1 is about $1,249 per 20 µg, while plantainoside D
is $122 for 1 mg. A group that expresses its own hUXS — which both labs below do
— removes 90% of the cost of the experiment. That is the real reason to ask an
academic lab rather than a CRO, and it is worth saying out loud in the email.

---

## Email A: Wood lab, University of Georgia

**To:** zac@bmb.uga.edu
**Subject:** One IC50 against hUXS — a specific, falsifiable test of a 2026 claim

Dear Dr. Wood,

I have been working independently on human UDP-xylose synthase as a cancer
target, and your lab's work on the hUXS mechanism and the mow mutation is the
reason I am writing to you rather than to a contract lab.

Summary of what I have: a 2026 *Advanced Science* paper (Sui et al.,
PMC13336104) reports that "plantainoside" inhibits UXS1 and synergises with
metformin in LUAD models. I went through its methods. The screening funnel is
docking of 17,676 compounds, 126 taken into a cell assay, and one chosen by
synergy with metformin. I could not find an enzyme assay, an IC50 against
recombinant UXS1, or any binding measurement anywhere in it. The UGDH-knockout
rescue shows the toxicity needs UDPGA flux, which is not the same as showing the
compound touches the enzyme.

I also checked the target itself against DepMap 24Q4: UXS1 is the 1,358th most
essential of 17,787 genes in LUAD lines and 55% of lines cross the dependency
threshold, so the target looks real even if the compound does not.

**The ask is one experiment, not a collaboration:** an IC50 for plantainoside D
against your hUXS preparation, with 0.01% Triton X-100 and a thiol-dependence
arm, because the compound is a bis-catechol that trips PAINS. One plate, ~60
wells. I would send the compound (TargetMol T5796, 99.97%) and cover consumables.

Either outcome is publishable in the small sense that matters: a real IC50 gives
the field its first enzyme-level UXS1 inhibitor measurement, and a null kills a
claim that is currently shaping metformin combination work.

I am attaching the evidence audit and the eight-pass docking report so you can
judge the reasoning before committing anything. I have no institution behind me
and no funding to offer; what I have is a specific question and the work already
done to make it cheap to answer.

Thank you for reading.

[Name]
[contact]

---

## Email B: Kim lab, UMass Chan Medical School

**To:** find the current address on the Kim lab page at UMass Chan (do not guess)
**Subject:** UXS1 inhibition — is there an enzyme-level measurement behind the plantainoside claim?

Dear Dr. Kim,

Your 2023 *Nature* paper on UXS1-dependent glucuronate detoxification is the
foundation the current UXS1-as-target literature is built on, and I have spent
several weeks trying to build on it computationally. Two things came out of that
which I think you would want to know.

First, the target holds up. Against DepMap 24Q4, UXS1 is the 1,358th most
essential of 17,787 genes in LUAD lines, with 55% of LUAD lines crossing the
dependency threshold against a nonessential control mean of -0.015. It is a
moderate, LUAD-enriched dependency rather than a LUAD-wide one — A549 sits at
-0.469, just above threshold, and HCC-827 at -0.089 — but the signal is real and
independent of your original experiments.

Second, the compound does not hold up. A 2026 *Advanced Science* paper reports
plantainoside as a specific UXS1 inhibitor identified by virtual screening. I
could not find an enzyme assay, an IC50, or a binding measurement in its methods;
the selection was made by synergy with metformin in cells, after docking. I
docked the same compound independently and it behaves exactly like an inert
molecule of its size, and it is PAINS-flagged.

**My question:** is there an enzyme-level measurement of plantainoside against
UXS1 that I have missed — in a supplement, a thesis, or unpublished? If there is,
I would like to cite it correctly and I will correct my write-up. If there is
not, would your lab consider running one IC50? Your group has the enzyme and the
knockout lines, and the experiment is a plate.

I am attaching the evidence audit and my docking report, including the passes
that failed, so the reasoning is checkable rather than asserted.

With respect for the work this is built on,

[Name]
[contact]

---

## Email C: a contract lab, if A and B do not answer

**To:** BellBrook Labs (Madison, WI) — also worth quoting: BPS Bioscience,
NorthEast BioLab, Creative Enzymes
**Subject:** Quote request: IC50 of one compound against recombinant human UXS1 (UDP-glucuronate decarboxylase)

Hello,

I would like a quote for a single, small assay, and I would rather describe it
precisely than ask for a discovery programme.

**Target:** recombinant human UXS1 (UDP-glucuronate decarboxylase 1, UniProt
Q8NBZ7). Substrate UDP-glucuronic acid, cofactor NAD+.

**Readout:** UDP-xylose formation. The published protocol is HPLC with UV at
262 nm after C18 clean-up, but I am open to any format that measures product —
including LC-MS/MS or a coupled enzymatic readout — provided the format is
validated against a UDP-xylose standard.

**What I need:**

1. IC50 for one compound (plantainoside D, CAS 147331-98-4) in a 12-point
   dilution series, triplicate.
2. The same for a matched catechol control (caffeic acid), because the test
   compound is a bis-catechol and I need to know whether any inhibition is the
   catechol rather than the molecule.
3. 0.01% Triton X-100 in all wells, and one arm with and one without 1 mM DTT.
4. A compound-only injection to confirm the compound's own UV absorbance does not
   co-elute with UDP-xylose.
5. Z' for the final assay, and DMSO tolerance.

**What I do not need:** a screen, a library, or a hit-to-lead campaign. One
compound, one control, one number.

Please also tell me whether you can supply the enzyme or whether I should, and
what the smallest billable scope is. I am an individual researcher, not a
company, and I would rather know now if that rules me out.

Thank you,

[Name]
[contact]

---

## What to expect

| route | cost | time | realistic outcome |
|---|---|---|---|
| Wood lab | consumables, ~$150 if they use their own enzyme | weeks to months | best scientific outcome; they can also tell you what the number means |
| Kim lab | same | weeks to months | highest stakes; they have the most reason to check |
| contract lab | likely $5,000-15,000 for assay development plus the run | 6-12 weeks | will probably propose a fluorescence format, which changes the question |

Send A and B first, both on the same day. A contract lab is what you do after
silence, not before.

One honest note: an unsolicited email from an independent researcher with no
affiliation is a long shot, and two long shots sent is not a plan. If neither
answers in three weeks, the fallback is not a third email — it is finding a local
university with an HPLC and a biochemistry department, where the same ask can be
made in person.

---

## Files referenced

`EVIDENCE-AUDIT.md`, `PAPER-UXS1-SCREEN.md`, `ASSAY-BRIEF.md`,
`dock/footprint.csv`, `dock/depmap_audit.txt`.

---

## Groups worth writing to, checked on 13 December 2026

The three letters above already name the Wood lab. Two more groups are a better
fit, and both were verified today rather than from memory.

### Bernd Nidetzky — TU Graz, Institute of Biotechnology and Biochemical Engineering

**Email:** bernd.nidetzky@tugraz.at (corresponding author address printed on the
2026 FEBS Letters paper)

Why: this is the group that solved the human UXS1 structure (Eixelsberger et al.,
*JBC* 2012, 1.26 Å, NAD+ and UDP bound) and worked out the mechanism. They still
publish on UXS1 — a 2026 FEBS Letters paper on the Ile181Asn short-stature variant
comes from the same institute. They have the enzyme, the assay and the expertise,
which is the entire ask.

Angle: they study UXS1 as an enzyme, not as a drug target. Ask about mechanism and
about whether an inhibitor exists, not about cancer.

### David Stokoe — Calico Life Sciences

**Email:** dhstokoe@calicolabs.com (corresponding author, *Cancer Res* 2025;85:4806)

Why: they published the KEAP1–NRF2–UXS1 axis, which is the closest existing work
to the biomarker claim in this repository. Our data agree on mechanism and add one
thing they did not test: 11 of 17 UGDH-high lines are KEAP1-wild-type and still
dependent.

Angle: do not ask them to run the assay. Ask whether an enzyme-level inhibitor
exists, because a group that has run UXS1 knockdown and metabolite profiling
almost certainly knows. Industry, so expect either a referral or silence.

### Zachary Wood — University of Georgia

Already letter A. Keep it: they work on both UGDH and UDP-xylose synthase by
structure and kinetics, and they are the group most likely to answer.

**What sending this actually requires.** Nothing here can send email. These are
addresses and angles, and the letters above are the drafts. A person has to press
send, and should attach `EVIDENCE-AUDIT.md` and `ASSAY-BRIEF.md` first.

---

## Email D: Nidetzky, TU Graz — the one worth sending first

**To:** bernd.nidetzky@tugraz.at
**Subject:** One IC50 against recombinant human UXS1 — a testable 2026 claim

Dear Professor Nidetzky,

I am not writing to propose a collaboration. I am writing to ask for one
measurement, and I would rather explain why it is worth your time than describe
my project.

Sui et al. (*Advanced Science* 2026, DOI 10.1002/advs.202510542) report
plantainoside as a UXS1-targeting agent that sensitises lung adenocarcinoma cells
to metformin. I went looking for the enzyme measurement behind that claim and
could not find one: the evidence is docking plus viability.
As far as I can tell no IC50 against recombinant human UXS1 has been published for
any compound, which is where your 2012 JBC structure and mechanism work is the
natural place to ask.

I can supply the compound and pay for it; the blocker is the enzyme and the assay,
not the money. The assay I would propose is the coupled HPLC one from the paper:
50 mM KPi pH 8.0, 5 mM UDP-GlcA, 0.5 mM NAD+, UDP-xylose read at 262 nm, with UDP
and NADH as internal weak positives and detergent and thiol counter-screens for
the catechol. If your group expresses hUXS1 already, this is a plate, not a
project.

A negative result is a useful result here. It would retire a compound that other
groups may otherwise spend months on, and I will report it either way.

If an inhibitor of UXS1 already exists in your hands or in the literature I have
missed, I would rather know that than run the assay.

Attached: a two-page audit of the claim, and the one-page protocol.

Kind regards,
[your name]

**Why this is the first letter:** they have the enzyme, the assay and the
mechanism, and the ask is one plate. The other two letters ask for more.
