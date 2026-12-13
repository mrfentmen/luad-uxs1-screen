# arXiv submission package

What is here, what arXiv needs, and what is missing. Read the last section before
uploading anything.

## Files

| file | purpose |
|---|---|
| `luad-uxs1-screen.pdf` | the manuscript, same file as `MANUSCRIPT.pdf` at the repository root |
| `abstract.txt` | the abstract as plain text, for the submission form |
| `metadata.txt` | title, author field, category, comments, licence note |

## Submission settings

- **Primary category:** `q-bio.QM` (Quantitative Methods). The paper is a
  computational audit, not a biology result.
- **Cross-list:** `q-bio.CB` (Cell Behavior), because the dependency data are
  cell-line data.
- **Licence:** arXiv's non-exclusive licence is fine; the repository is MIT for
  code and text, with a data-terms note. State the data terms in the comments
  field if arXiv allows the length.
- **Author:** one author, your name and affiliation. Nothing in the repository
  supplies these; fill them in yourself. Do not submit with a placeholder.
- **Comments field:** "13 pages, 6 figures. Computational study; no wet-lab data.
  Code and data: https://github.com/mrfentmen/luad-uxs1-screen"

## What is ready

- The PDF is the same 13-page file served on the site, with the corrections
  section included, so the submission and the public copy cannot diverge.
- The abstract is a separate text file because arXiv asks for it pasted into a
  form, not extracted from the PDF.
- Every number in the PDF is asserted in CI (`code/ci_assert.py`,
  `code/cross_doc.py`).

## What is missing, and it is the important part

**arXiv needs LaTeX source for most categories.** This machine has no LaTeX, no
pandoc and no TeX Live, and the manuscript is Markdown rendered to HTML and then
to PDF by Chrome. Uploading the PDF alone is accepted in a minority of cases and
can be rejected or returned by the moderators.

To produce source you need one of:

1. **LaTeX installed** (`tectonic` or TeX Live), plus a conversion of
   `MANUSCRIPT.md` to `.tex`. The tables and figures are simple; the two-column
   layout is not.
2. **arXiv's PDF-only route**, if the category allows it. Check the category's
   help page before uploading; do not assume.
3. **A manual port** in Overleaf, using the PDF as the reference output.

Until one of those is done, this package is a PDF plus metadata, not a finished
submission. Saying otherwise would be the same mistake the docking screen made:
a file that looks like the deliverable.

## Before you upload

1. Fill in the author field in `metadata.txt` and in the PDF, which currently has
   no author. An arXiv submission with a blank author is rejected.
2. Decide whether the corrections section (§7) belongs in a preprint. It refers to
   the repository and to earlier drafts. It is unusual in a preprint and entirely
   normal in a lab notebook; if you remove it, keep `CORRECTIONS.md` in the repo.
3. Check the data-terms sentence in the licence note against the terms of DepMap,
   TCGA and CPTAC. The repository note says derived public data keeps its
   sources' terms.
4. Rebuild the PDF (`python3 dock/mkhtml.py`, Chrome, `stamp_pdf.py`,
   `proof_pdf.py`) if anything above changes it.
