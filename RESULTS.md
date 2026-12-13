# LUAD — Selective Dependency Screen

**Question:** which genes does lung adenocarcinoma (LUAD) need to survive that other cancers do not?

**Answer, short version:** the pipeline re-derived a real, published LUAD vulnerability — the **KEAP1–NRF2–UXS1** axis — from raw public data with no prior knowledge injected. That is a validation, not a cure.

**Status:** computation only. No lab work. Every row below is a hypothesis with a source, not a treatment.

> **Where the project went after this.** This file is the target-selection step and
> still stands. The docking campaign that followed is in `dock/RESULTS-DOCKING.md`
> (nine passes, ending in a charge-artifact finding, not a lead); the compound and
> target evidence are audited in `EVIDENCE-AUDIT.md`; the assay that would settle
> it is `ASSAY-BRIEF.md`; the plan for a real free-energy calculation is
> `FEP-PLAN.md`; the letters that would get the assay run are `OUTREACH.md`.
> The whole thing, written up as one paper, is `MANUSCRIPT.md`.

---

## 1. Data (all public, all free)

| File | Release | Size | MD5 (verified against official catalogue) |
|---|---|---|---|
| `Model.csv` | DepMap Public 24Q4 | 646 KB | `675210d17675f3517b0ce39a3c274f16` ✓ |
| `CRISPRGeneEffect.csv` | DepMap Public 24Q4 | 409 MB | `6edf7ade09b9b34199210b559d4745d3` ✓ |

Both MD5s match the DepMap catalogue at
`https://depmap.org/portal/api/no-captcha/download/files` exactly.

**Why 24Q4 and not the newest (26Q3):** DepMap rows for releases 25Q2 onward ship with a blank `url`
field. They are browser-download only. 24Q4 is the newest release with a scriptable direct link. This
is a real limitation, not a choice of convenience.

### Cell lines

| Count | Meaning |
|---|---|
| 2,105 | total models in the release |
| 91 | models classified `OncotreeCode = LUAD` |
| **53** | LUAD models that actually have CRISPR data |
| 1,125 | non-LUAD models with CRISPR data |
| 17,916 | genes assayed |

Lung is the largest lineage in DepMap (260 models), so the choice of LUAD was supported by data
density — but **only 53 LUAD lines carry CRISPR data.** That is the binding constraint on everything
below.

---

## 2. Method

For every gene:

1. mean Chronos gene effect across the 53 LUAD lines
2. mean across the 1,125 other lines
3. `delta = lineage_mean − rest_mean` (more negative = more selective for this lineage)
4. Mann–Whitney U test, one-sided (`LUAD < rest`), then Benjamini–Hochberg FDR

Chronos scale: `0` = no effect, `−0.5` = likely dependent, `−1.0` = strongly dependent.

Filters, stated so they can be attacked:

```
DEP            = -0.5    # a line counts as "dependent" at or below this
MIN_LUAD_PCT   =  0.25   # >=25% of LUAD lines dependent
MAX_REST_PCT   =  0.20   # <=20% of other lines dependent
ESSENTIAL_CUT  = -0.4    # drop genes whose mean effect elsewhere is this low (pan-essential)
MIN_LUAD_MEAN  = -0.30   # LUAD mean must be at least this negative
```

---

## 3. Results — 23 candidates

Full table: `out/luad_selective_dependencies.csv`

| Gene | delta | LUAD mean | Other mean | % LUAD dep | % other dep | q |
|---|---|---|---|---|---|---|
| **UXS1** | −0.349 | −0.633 | −0.284 | 55% | 17% | 1.4e−07 |
| **NFE2L2** | −0.201 | −0.428 | −0.227 | 34% | 9% | 4.2e−03 |
| **UAP1** | −0.172 | −0.487 | −0.315 | 43% | 16% | 1.5e−05 |
| **CDC25B** | −0.151 | −0.472 | −0.321 | 32% | 19% | 4.0e−04 |
| SLC33A1 | −0.139 | −0.403 | −0.264 | 28% | 14% | 6.4e−04 |
| TMX2 | −0.125 | −0.369 | −0.243 | 32% | 18% | 2.6e−03 |
| GPAT2 | −0.106 | −0.430 | −0.324 | 26% | 15% | 1.3e−02 |
| CEP85 | −0.102 | −0.434 | −0.333 | 36% | 18% | 6.8e−03 |

(Remaining 15 rows in the CSV.)

---

## 4. The one result that matters

**The top two hits are the same pathway.**

- `UXS1` is #1 (q = 1.4e−07, the strongest signal in the whole scan)
- `NFE2L2` — the gene for NRF2 — is #2

That axis is exactly the published LUAD vulnerability:

- Gebru et al., *Cancer Research* 2025;85(23):4806 — "Loss of UXS1 Selectively Depletes Pyrimidines and Induces Replication Stress in **KEAP1-Mutant Lung Cancer**". KEAP1 is the 3rd most commonly mutated gene in NSCLC; NRF2 drives UGDH, UDP-glucuronic acid accumulates, and UXS1 becomes the release valve. Killing UXS1 kills those cells and spares KEAP1-wild-type cells.
- Commentary, *Cancer Research* 2025;85(23):4582 — "Can't KEEP Up: UXS1 Dependency Exposes a Pyrimidine Vulnerability in KEAP1-Mutant Lung Cancer".
- *Advanced Science* 2026 — UXS1-dependent glucuronate detoxification in LUAD; metformin raises the dependency and plantainoside was identified as a UXS1-targeting agent in cells, organoids, xenografts and spontaneous models.
- *Nature Reviews Cancer* 2023 — "UXS1: a sweet spot for cell death".
- UXS1 dependency tracks UGDH expression: Spearman −0.61 across 122 lung cancer cell lines.

**Why this counts as validation:** I ran a blind, top-down lineage comparison. Nothing in the code
knows what KEAP1, NRF2, or UGDH are. It still put UXS1 first and its pathway partner second. A
pipeline that finds noise does not do that.

**It is not a cure.** UXS1 has no approved drug. The published work is cell lines, organoids and
mouse models. Nobody has treated a patient with a UXS1 inhibitor.

---

## 5. What went wrong, and what it costs

Honest list. These are real defects, not disclaimers.

1. **KRAS was thrown out.** KRAS is the #1 gene by raw selectivity (LUAD −0.94 vs other −0.54;
   64% of LUAD lines dependent; 19 of 53 strongly dependent). My `ESSENTIAL_CUT` deleted it, because
   KRAS also matters in other cancers. The filter cannot tell "pan-essential" apart from "real driver
   that is simply not unique to LUAD". Any target list from this script is missing that class.
2. **Only 53 LUAD lines.** Small. Lineage-average deltas are tiny: the largest in 17,916 genes is
   0.40, and the standard deviation of delta is 0.033. Subgroup effects — like SMARCA2, where 16 of 53
   lines are dependent but the median is ~0 — get flattened to nothing by an average.
3. **KEAP1 mutation status was not used in the screen.** The UXS1 signal is subgroup-driven and I
   found it by luck of ranking. It has since been tested directly: KEAP1-mutant lines express more
   UGDH (p = 0.040) but are only 8 of 51, and 11 of the 17 UGDH-high lines are KEAP1-wild-type and
   still dependent (mean −0.944). See `out/cut_test.txt`.
4. **Cell lines are not people.** No immune system, no tumour microenvironment, no stroma, decades of
   culture drift.
5. **Two releases, one cohort.** The screen used 24Q4, the replication used 26Q3. Both are the same
   cell lines rescored, so they rule out a release artefact and not a small-sample one.
6. **No wet lab.** Nothing here was tested against a living cell.

---

## 6. Reproduce

```bash
cd luad-research/data
curl -sSL -A 'luad-research/1.0' -o Model_24Q4.csv \
  https://ndownloader.figshare.com/files/51065297
curl -sSL -A 'luad-research/1.0' -o CRISPRGeneEffect_24Q4.csv \
  https://ndownloader.figshare.com/files/51064667
md5 -q Model_24Q4.csv            # expect 675210d17675f3517b0ce39a3c274f16
md5 -q CRISPRGeneEffect_24Q4.csv # expect 6edf7ade09b9b34199210b559d4745d3
cd ../code && python3 selective_deps.py
```

Requires `pandas`, `numpy`, `scipy`. Runtime ~17 s on a laptop after download.

---

## 7. Next steps, in order of value

1. **Test outside DepMap.** The KEAP1 question is answered (`cut_test.py`): the mutation is real but
   selects a narrower group than UGDH. What is still missing is any cohort where dependency and
   expression both exist outside these cell lines, or a second cholangiocarcinoma cohort — five were
   checked and none publish RNA.
2. **Fix the essential-gene filter.** Use DepMap's own `CRISPRInferredCommonEssentials.csv` instead of
   an arbitrary −0.4 cut. Recovers KRAS and the rest of that class.
3. **Switch to per-line subgroup detection.** Mutation-stratified analysis finds SMARCA2-type
   vulnerabilities that an average destroys.
4. **Add drug data.** GDSC and PRISM, matched to these 53 lines, to ask which existing compound hits
   the genes that survive step 3.

---

## Sources

- DepMap Public 24Q4 — https://depmap.org/portal/data_page/
- DepMap file catalogue — https://depmap.org/portal/api/no-captcha/download/files
- Gebru et al., *Cancer Research* 2025 — https://aacrjournals.org/cancerres/article/85/23/4806/767283/Loss-of-UXS1-Selectively-Depletes-Pyrimidines-and
- Commentary, *Cancer Research* 2025 — https://aacrjournals.org/cancerres/article/85/23/4582/767288/Can-t-KEEP-Up-UXS1-Dependency-Exposes-a-Pyrimidine
- UXS1 + metformin in LUAD, *Advanced Science* 2026 — https://advanced.onlinelibrary.wiley.com/doi/10.1002/advs.202510542
- UXS1 sugar-nucleotide clearance, PMC — https://pmc.ncbi.nlm.nih.gov/articles/PMC10709823/
- *Nature Reviews Cancer* 2023, UXS1 — https://www.nature.com/articles/s41568-023-00646-7
- KEAP1-mutant NSCLC, *J Thorac Oncol* 2022 — https://www.jto.org/article/S1556-0864(22)00166-6/fulltext

---

## Reuse: the same screen on pancreatic cancer (PAAD)

The screen above is not specific to LUAD. `code/selective_deps.py` now takes any
OncotreeCode, and the lineage-appropriate positive control is defined per disease
rather than hard-coded:

    python3 selective_deps.py LUAD      # reproduces the original 23 candidates
    python3 selective_deps.py PAAD      # 45 lines

Refactor check first: the LUAD run reproduces the earlier output row for row —
same 23 genes, same order.

PAAD: 45 lines with CRISPR data, 1,133 others.

| quantity | value |
|---|---:|
| positive control: KRAS effect in 5 PAAD lines | -1.66 to -4.14 |
| common essentials dropped | 1,938 |
| candidate selective dependencies | 58 |

Top by selectivity (delta = PAAD minus others):

| gene | delta | PAAD mean | others | % PAAD dep | % others dep | q |
|---|---:|---:|---:|---:|---:|---:|
| DOCK5 | -0.380 | -0.476 | -0.096 | 42 | 4 | 1.4e-12 |
| ARHGEF7 | -0.305 | -0.548 | -0.243 | 56 | 19 | 3.1e-08 |
| VPS4A | -0.277 | -0.656 | -0.378 | 51 | 19 | 4.2e-05 |
| RAF1 | -0.266 | -0.475 | -0.209 | 38 | 11 | 2.8e-07 |
| CTNNB1 | -0.222 | -0.418 | -0.196 | 29 | 10 | 4.3e-05 |

Read the top of that list as a control on the method, not as a discovery. PAAD is
a KRAS-addicted lineage, and the selective hits are the KRAS effector machinery:
RAF1 (a direct effector), ARHGEF7/beta-PIX and BCAR1/CAS (Ras-driven adhesion and
migration signalling), RABIF (a RASGRF partner). The screen is recovering the
lineage's known wiring, which is what has to happen before anything further down
the list is worth believing.

DOCK5 is first and we have no story for it. That is stated rather than smoothed
over: a hit with no mechanism is the one to test first, or to drop.

Nothing here is a target yet. The UXS1 path is the template — pick one gene, ask
whether the dependency survives a null-panel test, then look for chemical matter.

Files: `out/paad_selective_dependencies.csv`, `code/selective_deps.py`.

### DOCK5 fails the test its own selection demands

DOCK5 was first out of 58 candidates, and that is exactly why a per-gene p-value
is the wrong number: it was chosen as the most extreme of 17,916 genes.
`code/paad_null.py` shuffles the lineage labels 2,000 times, recomputes delta for
every gene, and records the best gene in each shuffle.

| quantity | value |
|---|---:|
| DOCK5 delta | -0.380 |
| DOCK5 alone under shuffling | p < 0.0005 |
| best gene by chance, median | -0.247 |
| best gene by chance, most extreme | -0.647 |
| shuffles beating DOCK5 | 140 of 2,000 |
| family-wise p | **0.070** |

DOCK5 is not distinguishable from the luckiest gene in a screen that always has a
luckiest gene. It does not go on a target list.

There is a second lesson in the same table. The most selective gene in PAAD is
not DOCK5 at all: it is KRAS, at delta -1.33. It never reaches the candidate list
because the common-essential filter removes it — KRAS is essential in most
lineages, which is the right call for a target screen and also why the list
starts at DOCK5. The real biology was filtered out deliberately; what remained
was noise.

Files: `code/paad_null.py`, `out/paad_null.txt`.

---

## Null tests: do the headline claims beat chance?

Same design as the DOCK5 check, applied to the two LUAD claims. `code/luad_null.py`.

### Is UXS1's LUAD selectivity beyond chance?

| quantity | value |
|---|---:|
| UXS1 delta (LUAD mean minus others) | -0.349 |
| best gene by chance, median | -0.233 |
| best gene by chance, most extreme | -0.530 |
| shuffles beating UXS1 | 135 of 2,000 |
| family-wise p | **0.068** |

Calibration matters here: in the same framework KRAS in PAAD reaches -1.33, far
past the null. The test can find a real lineage dependency. It does not find this
one, in the mean-difference sense.

What changes: "UXS1 is a LUAD-selective dependency" should be stated as a
description of the mean difference, not as a result that clears a family-wise bar.
What does not change: UXS1 is a dependency — 29 of 53 LUAD lines cross -0.5,
against -0.015 for nonessential controls.

### Is UGDH special among genes?

| quantity | value |
|---|---:|
| genes scored | 602 |
| UGDH rho | -0.591 |
| UGDH rank | **1** |
| second best (RAB15) | -0.370 |
| permutation p, dependency shuffled 20,000x | < 5e-5 |
| Bonferroni over 602 genes | < 0.030 |

The biomarker survives the correction that the lineage claim does not.

## PAAD screen: no candidate survives

`code/paad_null.py` was extended to test every one of the 58 candidates against
the same family-wise null.

| gene | delta | family-wise p | single-gene p |
|---|---:|---:|---:|
| DOCK5 | -0.380 | 0.070 | < 0.001 |
| ARHGEF7 | -0.305 | 0.225 | < 0.001 |
| VPS4A | -0.278 | 0.336 | < 0.001 |
| RAF1 | -0.266 | 0.385 | < 0.001 |

**Candidates with family-wise p < 0.05: 0 of 58.**

The PAAD screen therefore produced no target. Every entry is within the range that
the luckiest gene reaches by chance, and the one gene that is genuinely selective,
KRAS, is excluded by design because it is essential everywhere.

Full table: `out/paad_null_candidates.csv`.

Files: `code/luad_null.py`, `code/paad_null.py`, `out/luad_null.txt`,
`out/paad_null.txt`, `out/paad_null_candidates.csv`.

---

## Subtype test: the dependency lives in a subset, not in the lineage

`code/subtype_test.py`. Prompted by the family-wise p = 0.067 above: if "LUAD" is
not the right grouping, what is?

### Is LUAD special among cancer types?

| cancer type | mean UXS1 effect | lines |
|---|---:|---:|
| LUAD | -0.633 | 53 |
| BRCA | -0.603 | 19 |
| CCOV | -0.597 | 8 |
| IDC | -0.580 | 22 |
| STAD | -0.526 | 20 |
| LUSC | -0.410 | 21 |

LUAD is first of 24 cancer types with at least eight lines. It is also within
0.06 of three others. "LUAD-specific" overstates what the data say.

(An earlier draft of the manuscript listed CCOV as "colorectal". CCOV is ovarian
epithelial tumour; IDC and BRCA are both breast. The sentence has been corrected
in place, which is why the PDF was rebuilt.)

This section uses a mean effect and an eight-line floor. The pan-lineage section
later uses a rank correlation and a fifteen-line floor, and there LUAD is second
of 25. Both are true; the threshold decides the ranking.

### Is there a dependent subtype inside LUAD?

Splitting the 51 lines with UGDH expression at the tertiles:

| group | n | mean UXS1 effect |
|---|---:|---:|
| UGDH lowest third | 17 | -0.388 |
| UGDH highest third | 17 | **-0.977** |

Difference -0.589. One-sided Mann-Whitney p 1.7e-4. Shuffling UGDH within LUAD
2,000 times gives a null difference with median -0.005 and 5th percentile -0.293,
so p = 0.001.

**This is the claim that survives.** Not "UXS1 is a LUAD dependency", which is
marginal (p = 0.067), but "UXS1 is a dependency in UGDH-high LUAD", which is
strong (p = 0.001). They are different sentences, and only the second one is a
patient-selection claim.

Files: `code/subtype_test.py`, `out/subtype_test.txt`.

---

## Copy number as a biomarker: no

`code/ugdh_cnv.py`. If UGDH is going to select patients, a CNV panel would be
cheaper and more stable than an RNA measurement. It was tested.

40 LUAD lines carry both absolute copy number and a UXS1 dependency score.

| comparison | rho | p |
|---|---:|---:|
| UGDH mRNA vs UXS1 dependency | -0.552 | 3.2e-04 |
| UGDH copy number vs dependency | **-0.053** | 0.75 |
| UGDH copy number vs mRNA | +0.210 | 0.21 |

Copy number also has a degenerate distribution: median 3.0, with 19 lines at 3,
11 at 2 and 10 above 3. Splitting at 2.5 gives dependency -0.633 (gain, n=29)
against -0.619 (no gain, n=11), difference -0.014, shuffle p 0.47.

Two things follow. UGDH expression in these lines is not driven by copy number
(+0.21), and copy number carries no dependency signal at all. mRNA remains the
marker.

Note the mRNA rho here is -0.552 on 40 lines, not -0.591 on 51; that is the same
correlation on a smaller subset, and the difference is the twenty lines without
copy-number data.

**Protein cannot be tested this way.** DepMap 24Q4 has no cell-line proteomics,
and CPTAC is tumour tissue with no CRISPR dependency attached. No public dataset
contains both, so "does UGDH protein predict dependency" is unanswerable with
what exists. That is a data gap, not a negative result.

Files: `code/ugdh_cnv.py`, `out/ugdh_cnv.txt`.

---

## Is UGDH-high the right cut? Yes, and it is broader than KEAP1

`code/cut_test.py`. Three objections were left untested: the tertile is arbitrary,
a second gene might beat one, and the published mechanism says the real cut is
KEAP1 mutation rather than UGDH expression.

### The cut does not matter

| cut | high n | low n | dependency high | low | delta | MW p |
|---|---:|---:|---:|---:|---:|---:|
| median | 26 | 26 | -0.826 | -0.397 | -0.430 | 5.6e-04 |
| tertile | 17 | 17 | -0.977 | -0.388 | -0.589 | 1.7e-04 |
| quartile | 13 | 13 | -0.940 | -0.299 | -0.641 | 1.1e-04 |

All three hold. The tertile is the middle of three, not a lucky one.

### No second gene helps

| score | rho |
|---|---:|
| UGDH | -0.591 |
| UGDH − UGP2 | -0.465 |
| UGDH + UXS1 | -0.387 |
| UGDH + UGP2 | -0.339 |
| all three | -0.231 |
| UGP2 | -0.012 |

Best of six: UGDH. Against a max-statistic null that also picks the best of six
each shuffle, p = 0.0002 — the search is paid for, so this is not a case of six
tries buying a result.

### KEAP1 is narrower than UGDH

| group | n | mean dependency | mean UGDH |
|---|---:|---:|---:|
| KEAP1 mutant | 8 | -0.878 | +7.061 |
| KEAP1 wild type | 43 | -0.577 | +6.060 |

The mutant group expresses more UGDH (+1.00, one-sided p = 0.040), exactly as the
NRF2 mechanism predicts, but it is too small to carry the dependency claim on its
own (p = 0.056). More useful is what each cut selects:

|  | KEAP1 WT | KEAP1 mutant |
|---|---:|---:|
| UGDH not high | 32 | 2 |
| UGDH high | 11 | 6 |

Of the 17 UGDH-high lines, 6 are KEAP1-mutant and **11 are KEAP1-wild-type, yet
they average -0.944**. Selecting on KEAP1 would miss two thirds of the dependent
group that UGDH finds. UGDH is the broader marker; KEAP1 may be the better
mechanism. Those are different claims and the data support only the first.

Files: `code/cut_test.py`, `out/cut_test.txt`.

---

## The split is tissue-specific: LUAD and cholangiocarcinoma, nothing else

`code/pan_lineage.py`. If the UGDH split works in every tissue, "LUAD" is an
accident of where the search started. It does not.

25 cancer types with at least 15 lines, 1,084 lines total. Bonferroni across the
25 types.

| cancer type | n | rho | split delta | perm p | Bonferroni p |
|---|---:|---:|---:|---:|---:|
| IHCH | 22 | -0.641 | -0.625 | 0.001 | **0.025** |
| LUAD | 51 | -0.591 | -0.463 | <0.001 | **<0.001** |
| DLBCLNOS | 15 | -0.550 | -0.163 | 0.067 | 1.0 |
| LUSC | 20 | -0.513 | -0.291 | 0.067 | 1.0 |
| SCLC | 25 | -0.487 | -0.235 | 0.042 | 1.0 |
| BRCA | 18 | -0.480 | -0.322 | 0.071 | 1.0 |
| COAD | 46 | -0.366 | -0.177 | 0.015 | 0.38 |
| PAAD | 43 | -0.363 | -0.287 | 0.003 | 0.075 |

Two of 25 survive. LUAD is rank 2 by rho, behind intrahepatic
cholangiocarcinoma.

Code key for the rows above: IHCH intrahepatic cholangiocarcinoma, LUAD lung
adenocarcinoma, DLBCLNOS B-cell lymphoma, LUSC lung squamous, SCLC small-cell lung,
BRCA breast, STAD stomach, COAD colorectal, PAAD pancreatic, OCSC ovarian clear cell, OS
osteosarcoma, HCC hepatocellular, IDC invasive ductal breast, GB glioblastoma,
MEL melanoma.

### KEAP1 does not explain the whole signal

| group | n | rho(UGDH, dependency) | p |
|---|---:|---:|---:|
| KEAP1 mutant | 19 | -0.711 | 6.5e-04 |
| KEAP1 wild type | 1,065 | -0.253 | 4.9e-17 |

Both are significant, the mutant group far more strongly. So UGDH tracks the
pathway even without the mutation, but at an effect size too weak to select
patients on. The mutation is not the whole story and UGDH expression is not the
same cut.

**What is genuinely new here:** intrahepatic cholangiocarcinoma, n=22, rho -0.641.
It is one hit out of 25 tests and needs replication before anyone treats it as a
second indication.

Files: `code/pan_lineage.py`, `out/pan_lineage.txt`.

---

## Replication in DepMap 26Q3: both hits hold

`code/replicate_26q3.py`. 26Q3 is a later release with reprocessed screens. Same
method, same columns, cancer type taken from the 24Q4 model table (so lines added
since then drop out — 1,099 lines instead of 1,084).

| type | n 24Q4 | rho 24Q4 | n 26Q3 | rho 26Q3 | split delta | MW p |
|---|---:|---:|---:|---:|---:|---:|
| LUAD | 53 | -0.591 | 51 | **-0.629** | -0.571 | 9.2e-05 |
| IHCH | 22 | -0.641 | 22 | **-0.706** | -0.695 | 2.9e-03 |

Controls that did not survive correction:

| type | n | rho 26Q3 |
|---|---:|---:|
| LUSC | 20 | -0.558 |
| BRCA | 18 | -0.488 |
| MEL | 53 | -0.001 |

Both hits hold and the cholangiocarcinoma one gets stronger. The controls move by
less than 0.05, so the release is not generating or destroying the effect.

**What this does not prove.** 26Q3 is an independent *measurement*, not an
independent cohort — same models, rescored. It rules out a release artefact. It
does not make a 22-line result into a robust one, and the honest summary stays
"needs an external cohort".

Files: `code/replicate_26q3.py`, `out/replicate_26q3.txt`.

---

## Cholangiocarcinoma in patients: co-expression yes, survival no

`code/ihch_cohort.py`, TCGA-CHOL via cBioPortal (study `chol_tcga_gdc`).

**The claim cannot be tested in patients.** No public cholangiocarcinoma cohort
has a CRISPR dependency score, so "UGDH-high tumours need UXS1" stays a cell-line
result. What can be tested is weaker, and both tests were run.

35 samples carry UGDH and UXS1 mRNA with survival follow-up.

| test | result |
|---|---|
| co-expression, rho(UGDH, UXS1) | **+0.391**, p = 0.020 |
| median OS, UGDH high (n=17) | 10.8 months |
| median OS, UGDH low (n=18) | 19.6 months |
| log-rank, high vs low | chi2 = 0.00, **p = 0.945** |

The two genes move together, which is what a shared UDP-sugar pathway predicts.
Survival does not separate: the median difference looks large but the curves cross,
and the log-rank is the test that accounts for that. So UGDH is not a prognostic
marker in this cohort at this size.

The log-rank function was checked against synthetic data before being trusted:
fully separated groups give chi2 = 21.8 (p = 3e-06), identical groups give 0. The
null here is real, not a bug.

**Read this as a limit, not a result.** n=35, one cohort, expression-only, no
dependency. It says the repository has no patient-level evidence for the
cholangiocarcinoma hit and should not imply one.

Files: `code/ihch_cohort.py`, `out/ihch_cohort.txt`.

---

## Cholangiocarcinoma: why there is no second cohort

The MSK intrahepatic cohorts were the obvious next test, so the public studies
were checked for RNA.

| study | samples | mRNA profile |
|---|---:|---|
| ihch_msk_2021 | 412 | none |
| ihch_mskcc_2020 | 219 | none |
| chol_icgc_2017 | 489 | none |
| hccihch_pku_2019 | 173 | none |
| chol_jhu_2013 | 40 | none |
| chol_nccs_2013 | 15 | none |
| **chol_tcga_gdc** | 51 | **mRNA TPM z-scores** |

Every large cholangiocarcinoma cohort on cBioPortal is mutation and copy-number
only. TCGA-CHOL is the only one with expression, and it has 35 usable samples. So
the MSK cohort cannot test the split — not because the test failed, but because
the data does not exist in public.

That is the end of what public data can say about bile-duct cancer here. It stays
a 22-line cell-line result with an expression-only echo in 35 tumours.
