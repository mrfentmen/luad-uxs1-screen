# arXiv submission package

**Before you upload, in one line:** fill `AUTHORS.md`, run `python3 dock/mktex.py`
and `tools/tectonic -X compile arxiv/luad-uxs1-screen.tex`, and decide whether §7
stays. Nothing else blocks submission.

What is here, how it was built, and what a human still has to do.

## Files

| file | purpose |
|---|---|
| `luad-uxs1-screen.tex` | LaTeX source, generated from `MANUSCRIPT.md` by `dock/mktex.py` |
| `luad-uxs1-screen.pdf` | the compiled source, 13 pages, built by `tectonic` |
| `figures/` | the six figure PNGs, copied from `../figures/` |
| `abstract.txt` | the abstract as plain text, for the submission form |
| `metadata.txt` | title, author field, category, comments, licence note |
| `cover-letter.txt` | note for moderation, plus the paragraph explaining §7 |
| `upload.sh` | runs the whole preparation, and refuses unless name, affiliation and email are filled |
| `form-answers.txt` | the arXiv web form as a copy-paste block |

## How it was built

No TeX was installed on the machine. Homebrew's `tectonic` formula failed on this
macOS version (`brotli: undefined method 'manifest_sha256'`), so the release binary
was downloaded into `tools/` and used directly:

    python3 dock/mktex.py
    tools/tectonic -X compile arxiv/luad-uxs1-screen.tex

`mktex.py` converts only the Markdown subset the manuscript uses. It is not a
general converter. Re-run both commands after any edit to `MANUSCRIPT.md`.

## Submission settings

- **Primary category:** `q-bio.QM` (Quantitative Methods). The paper is a
  computational audit, not a biology result.
- **Cross-list:** `q-bio.CB` (Cell Behavior), because the dependency data are
  cell-line data.
- **Licence:** arXiv's non-exclusive licence. Repository code and text are MIT;
  derived public data keeps its sources' terms.
- **Author:** fill in `AUTHORS.md`, then `arxiv/metadata.txt` and the `\author{}`
  line of the `.tex`. The build currently prints "Author to be supplied" so the
  omission is visible on page 1 rather than hidden.
- **Comments field:** "13 pages, 6 figures. Computational study; no wet-lab data.
  Code and data: https://github.com/mrfentmen/luad-uxs1-screen"

## What is checked automatically

`code/arxiv_audit.py`, run in CI:

- every number in `abstract.txt` appears in `MANUSCRIPT.md`
- the metadata title is the manuscript title
- no author email has been invented
- the package PDF's page count matches what the README claims
- the `.tex` exists and carries the right title

## What a human still has to do

1. Fill `AUTHORS.md`, then the `.tex` and `metadata.txt`. An arXiv submission with
   a blank author is rejected.
2. Read the `.tex` before uploading. It is generated: the prose and tables are
   faithful, but the LaTeX is plain `article` with `[H]` floats, not a polished
   journal layout.
3. Decide whether the corrections section (§7) belongs in a preprint. It refers
   to the repository and to earlier drafts. Removing it is defensible; keeping it
   is the point of the paper.
4. Check the data-terms sentence against DepMap, TCGA and CPTAC terms.

## Known limitations of the build

- Pagination is set independently of the Chrome-rendered `MANUSCRIPT.pdf`. Both
  are 13 pages now, but LaTeX sets type differently and the page breaks do not
  correspond one to one. The content is the same source, checked word for word.
- Tectonic prints underfull-hbox warnings in the two-column data table. They are
  cosmetic; the build has no overfull boxes.
- The converter escapes LaTeX specials, so a literal `$` in the prose will appear
  as `\$` rather than starting maths. Nothing in this manuscript needs maths mode
  beyond the symbols already mapped.
