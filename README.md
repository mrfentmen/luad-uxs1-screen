# A virtual screen of UXS1 in lung adenocarcinoma that measured its own failure

Computation only. No wet-lab data in this repository.

**Read it online:** https://mrfentmen.github.io/luad-uxs1-screen/ — the plain-language
version, with the PDF one click away. Built from `SUMMARY.md`, so it cannot drift.

UXS1 (UDP-glucuronate decarboxylase 1, UniProt Q8NBZ7) clears the UDP-glucuronic
acid that UGDH produces. A 2026 paper reports it as a LUAD dependency with a
natural-product inhibitor found by virtual screening. Both halves are checkable,
so this repository checks them.

**Result in plain words.** The target is real, but only for some patients.

About half of lung-cancer cell lines need UXS1 to survive, and the ones that need
it most are the ones with high UGDH. That holds wherever the cut is drawn, it
beats every two-gene score, it survives a shuffled null, and it repeats in a newer
release of the same data. It also holds in bile-duct cancer, and in none of the
other 23 cancers tested.

What does not hold: the lineage on its own is only marginal (p = 0.067); copy
number is useless as a test; KEAP1 mutation selects a narrower group than UGDH;
the biomarker does not translate to survival; and the published inhibitor has no
enzyme measurement behind it.

The docking campaign found the pocket and could not rank. It produced candidates
at every stage and none survived a control - survivor count tracked box volume,
the original box could not contain the reference ligand, and the 51-88 kcal/mol
margin was a charge artifact from a dianion making four arginine salt bridges. A
pipeline that cannot tell a binder from a non-binder can produce no evidence for a
drug, and is not capable of producing evidence against one either.

So: no cure, no compound, one honest biomarker hypothesis — UXS1 is a dependency
in UGDH-high LUAD.

## Read this first

| file | what it is |
|---|---|
| `SUMMARY.md` | plain-language version, no jargon, five minutes |
| `AUDIT-2P.pdf` | two pages on the inhibitor claim, attached to the email |
| `email-nidetzky.txt` | the letter, ready to paste and send |
| `MANUSCRIPT.pdf` | the whole thing, 13 pages, figures included |
| `MANUSCRIPT.docx` | same, editable |
| `MANUSCRIPT.md` | source text |
| `EVIDENCE-AUDIT.md` | the two published claims, audited against their own evidence |
| `RESULTS-DOCKING.md` | nine passes, chronological, every retraction kept |
| `RESULTS.md` | target selection, then the PAAD (pancreatic) reuse and the null tests |
| `PROPOSAL.md` | one page asking an assay lab to run that plate |
| `ASSAY-BRIEF.md` | the one plate that would settle the inhibitor question |
| `FEP-PLAN.md` | what a real free-energy calculation would cost |
| `OUTREACH.md` | the letters that would get the assay run |
| `SCREEN-FAILED.md` | one page, plain words: why the docking screen failed |
| `SCREEN-FAILED.pdf` | the same page as a PDF, for anyone who will not open GitHub |
| `RETROSPECTIVE.md` | what the process got right and wrong, and the rules worth keeping |
| `CORRECTIONS.md` | every error found after publication, dated |
| `AUTHORS.md` | the one place author details are filled in, deliberately blank |
| `arxiv/` | LaTeX source, compiled PDF, abstract, metadata, submission notes |

## Which PDF

Three PDFs, three jobs. Read them in this order:

| file | pages | what it is for |
|---|---:|---|
| `SCREEN-FAILED.pdf` | 1 | the failure story in plain words, no jargon |
| `AUDIT-2P.pdf` | 2 | only the inhibitor claim, written for the lab being asked to test it |
| `MANUSCRIPT.pdf` | 13 | everything: docking, dependency data, survival, methods, corrections |

The LaTeX build in `arxiv/` (`luad-uxs1-screen.pdf`) is the same text typeset
differently, also 13 pages. Use it for the submission, not for reading.

## Reproducing

Python 3 with numpy, scipy, pandas, matplotlib, RDKit, Meeko, OpenMM (amber14SB,
OBC2, OpenFF 2.1.0), AutoDock Vina, PyMuPDF and Pillow. `requirements.txt` covers
the subset the CI checks need. Docking used 2B69 from the
PDB. No credentials are needed: every input is public, from the DepMap 24Q4
figshare release, the cBioPortal public API, or the RCSB.

```
code/selective_deps.py LUAD      # dependency screen, any OncotreeCode
code/paad_null.py                # family-wise permutation null for PAAD (pancreatic)
code/luad_null.py                # the same for the two LUAD claims
dock/depmap_strip.py             # pull UXS1 out of the 428 MB matrix
dock/depmap_audit.py             # dependency statistics
dock/depmap_biomarker.py         # UGDH versus dependency
dock/depmap_null.py              # 593-gene panel
dock/tcga_fetch.py               # TCGA LUAD from cBioPortal
dock/tcga_survival.py            # Kaplan-Meier, log-rank, Cox
dock/cptac_protein.py            # CPTAC protein, including the sanity check
dock/cptac_phospho.py            # p-UGDH(S476)
dock/mkfig.py                    # figures
dock/mkhtml.py, dock/mkdocx.py   # PDF source and DOCX
dock/stamp_pdf.py, dock/proof_pdf.py   # page furniture and layout checks
```

The docking directories (`*_out`, `lig*`, `docked`, `resc`) and the 428 MB DepMap
matrix are not in the repository; both are regenerated or re-downloaded.

## What is not here

The decisive experiments have not been run. The enzyme assay needs the compound
(`ASSAY-BRIEF.md`) and a lab. The binding free energies need a Linux GPU
(`FEP-PLAN.md`). The cell work needs A549 or PC9, which ATCC will not sell to an
individual. Nothing in this repository claims otherwise, and the manuscript's
limitations section says so explicitly.

## Repo contents by area

- `code/` — lineage screens and permutation nulls
- `dock/` — docking pipeline, MM/GBSA, DepMap/TCGA/CPTAC analyses, document build
- `figures/` — the six manuscript figures, generated by `dock/mkfig.py`
- `out/` — analysis outputs, including `proof/` page renders used to check layout

## Checks

`.github/workflows/checks.yml` downloads the DepMap matrix (cached on the
figshare file id), reruns the two permutation nulls and the subtype test, then
runs `code/ci_assert.py`, which fails if any published number has drifted. The
scripts are seeded, so a change in behaviour shows up as a failed assertion
rather than as a table that quietly says something else. The last step rebuilds
the project page and fails if `docs/` does not match `SUMMARY.md` or the PDF, so
the public page cannot drift from the repository. A `tex` job compiles the
submission package from an empty directory, and a `site` job clicks every anchor
on the built page at 390 px in a real browser.

`CHECKS.md` says what each check protects, how to run it by hand, and what none of
them can see.

## Licence

MIT for the code and the text — see `LICENSE`. The derived public-data subsets
keep their sources' terms (DepMap CC BY 4.0, TCGA/CPTAC via cBioPortal), and
`LICENSE` says so at the bottom.
