# Plan: the free-energy calculation this project could not run

Pass 8c ended the docking story with a specific finding: the search works, every
ligand lands in the substrate pocket, and the scoring cannot rank across a
charge difference. UDP is a dianion in an arginine pocket; a neutral drug is not.

That is not a problem that a better rescoring function fixes. It is the problem
that absolute binding free energy calculations exist for. This document is the
protocol, the cost, and the failure modes — written so it can be executed rather
than admired.

Nothing here was run. Every number marked *estimate* is an estimate, and the
first step below is how to replace those estimates with measurements.

---

## 1. Why absolute, not relative

Relative binding free energy (RBFE) needs a common scaffold: you morph ligand A
into ligand B inside the pocket. It is 5 to 10 times cheaper than absolute and
much more reliable, and it is the wrong tool here. The seven ligands are UDP,
NAD, three integrase inhibitors, a kinase inhibitor, a CFTR corrector and a
bis-catechol glycoside. There is no path between them that stays inside a
pocket.

Absolute binding free energy (ABFE) computes each ligand independently: decouple
it from the protein, decouple it from water, and take the difference. No shared
scaffold is needed, and — this is the point — a dianion is never compared to a
neutral molecule in the same equation. Each is annihilated in its own leg. That
is precisely the defect pass 8c found.

If a congeneric series is ever made around one of these, switch to RBFE
immediately and skip this plan.

---

## 2. Protocol

### 2.1 Inputs

| item | source | note |
|---|---|---|
| receptor | 2B69, chain A | the UDP site, same model as passes 5-8 |
| missing loops | build or truncate | 2B69 has disordered side chains; **decide explicitly**, do not silently rebuild |
| ligand parameters | OpenFF 2.1.0 or GAFF2 | must be one choice for all seven |
| poses | `final_out/*_udp2b69.pdbqt` mode 1 | pass 8b confirms they are in the pocket |
| water | TIP3P, 15 Å padding | ~55,000-65,000 atoms total |
| ions | neutralize + 150 mM NaCl | UDP is -2, so this matters |

### 2.2 Alchemy

- `openmmtools.alchemy.AbsoluteAlchemicalFactory`, soft-core, 12 to 16 windows.
- Two legs per ligand: **complex** (in the pocket) and **solvent** (free in water).
- Replica exchange across λ (HREX) rather than plain sequential windows. Plain
  windows at 5 ns are where most ABFE underestimates come from.
- 300 K, Monte Carlo barostat, 2 fs timestep, hydrogen mass repartitioning.

### 2.3 What must be reported with the number

- ΔG per leg, per replicate, with the overlap matrix between windows.
- The two replicates' spread. If it exceeds 1.5 kcal/mol, the run is not done.
- Whether the ligand stayed in the pocket. A pose that leaves and comes back is
  a result about the pose, not about binding.

### 2.4 The charge problem, stated plainly

UDP carries -2. ABFE on a charged ligand needs the alchemical leg to keep net
charge consistent, needs the neutralizing counterions to be treated identically
in both legs, and needs a finite-size correction. This is the part where
published ABFE set-ups most often differ from each other and where a positive
result is most likely to be an artifact.

**Therefore the validation gate in section 4 is not optional.** A protocol that
cannot reproduce UDP binding has not been set up correctly, and its verdict on
dabrafenib is worthless.

---

## 3. Cost

### 3.1 GPU prices, read 13 December 2026

| provider | GPU | $/GPU-hour | source |
|---|---|---:|---|
| Vast.ai | A100 80GB | from **$0.68** | gpuperhour.com, costsignal.org |
| Vast.ai | L40S 48GB | from **$0.73** | costsignal.org |
| RunPod (community) | A100 SXM 80GB | **$1.39** | runpod.io/pricing |
| RunPod (secure) | A100 PCIe 80GB | **$2.09** | runpod.io/pricing |
| RunPod (secure) | L40S 48GB | **$1.09** | runpod.io/pricing |
| RunPod (secure) | H100 PCIe 80GB | **$2.89** | runpod.io/pricing |
| Lambda | H100 80GB | $3.79 | sub-pulse.com |
| AWS | H100 (p5.48xlarge) | $6.88 | AWS price list |
| Azure | H100 | $12.29 | economize.cloud |

The spread on the same GPU is 4 to 5 times. For a job that runs unattended for
days, take the secure/on-demand tier, not the cheapest interruptible slot.

### 3.2 Time, with the assumption exposed

Throughput *estimate* for a ~60,000 atom explicit-solvent system in OpenMM 8
with mixed precision:

| GPU | ns/day (estimate) |
|---|---:|
| L40S 48GB | 60 |
| A100 80GB | 110 |
| H100 80GB | 180 |

These are literature-typical figures, **not measured on these providers**. Step
0 below measures them for $20.

### 3.3 Two scenarios, seven ligands

| | screening grade | publication grade |
|---|---|---|
| windows | 12 | 16 |
| ns per window | 5 | 10 |
| ns per replicate | 60 | 160 |
| replicates | 2 | 3 |
| ns per ligand | 120 | 480 |
| solvent leg overhead | +10% | +10% |
| **total ns** | **924** | **3,696** |

Cost at the three realistic price points:

| GPU | GPU-days | at $1.09/hr (L40S secure) | at $2.19/hr (A100 secure) | at $2.89/hr (H100 PCIe) |
|---|---:|---:|---:|---:|
| L40S (60 ns/day) | 15.4 -> 61.6 | **$403 -> $1,612** | not applicable | not applicable |
| A100 (110 ns/day) | 8.4 -> 33.6 | not applicable | **$441 -> $1,766** | not applicable |
| H100 (180 ns/day) | 5.1 -> 20.5 | not applicable | not applicable | **$356 -> $1,423** |

**Budget: about $400 for a number with error bars you would not publish, about
$1,700 for one you might.** Wall time is the same as the GPU-days divided by the
number of GPUs; rent four in parallel and the publication-grade run finishes in
about eight days.

Storage and egress are small: trajectories at 10 ps intervals are a few GB per
ligand. Budget $20.

### 3.4 What the money does not buy

- It does not buy a binder. The likely outcome is that all five drugs come out
  positive (non-binding) and UDP and NAD come out negative, which confirms
  pass 8c and closes the question for about $400.
- It does not fix a wrong pose. If the docking pose is wrong, ABFE computes the
  free energy of a wrong pose very accurately.
- It does not handle the 2B69 disordered loops. If those loops line the pocket
  entrance, the answer depends on a modelling decision made in five minutes.

---

## 4. Validation gate, before spending the $1,700

Run these in order. Stop at the first failure.

1. **$20 benchmark.** One GPU, six hours. Build the UDP complex leg, run one λ
   window for one hour, measure ns/day. Replace every estimate in section 3.2
   with the measurement. This is the cheapest step and it changes the budget
   most.
2. **UDP and NAD must bind.** ABFE for UDP should land in the -8 to -12 kcal/mol
   range (its Km is micromolar), and NAD should also be negative. If UDP comes
   out positive, the set-up is wrong — most likely the charge handling — and no
   other number from the run can be used.
3. **Reproducibility.** Two independent replicates of UDP within 1.5 kcal/mol.
   A method that cannot reproduce its own easiest case cannot rank drugs.
4. **A known negative.** One of the five drugs must come out clearly positive.
   If dabrafenib comes out at -10 kcal/mol, suspect the pose before believing it.

Only after 1 to 4 pass is a drug number meaningful.

---

## 5. What this would decide

| outcome | reading |
|---|---|
| all five drugs positive, UDP/NAD negative | pass 8c confirmed; the site is right, the drugs do not bind, the docking screens were measuring nothing. Project's docking branch closes cleanly. |
| one drug negative and within a few kcal/mol of UDP | a real discrepancy with pass 8, and the first computational signal in this project worth following |
| UDP itself positive | the protocol is broken. Do not interpret anything. |

Note what is absent: none of these outcomes produces an inhibitor. ABFE ranks
binding; it does not find chemistry. That is why the assay in `ASSAY-BRIEF.md`
and the outreach in `OUTREACH.md` are the higher-value moves, and this plan is
second.

---

## 6. Software, concretely

On a Linux GPU box, none of the macOS problems in this project exist:

```
micromamba create -n fep python=3.11
micromamba install -n fep -c conda-forge openmm openmmtools openmmforcefields \
    openff-toolkit pdbfixer mdtraj
```

`openff-toolkit` pulls PyTorch from PyPI and it installs fine on Linux. That was
the single blocker on the Mac.

Ready-made drivers worth reading before writing your own:
`openmmtools` ABFE examples, and the `perses` project for the same physics with
more machinery.

---

## 7. One line

About $400 and one week answers whether the five drugs bind at all, with a
validation gate that must pass first. Run the $20 benchmark before believing any
number above.
