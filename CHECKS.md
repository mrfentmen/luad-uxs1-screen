# What the checks protect

Every claim in this repository is re-derived or re-read by something on every
push. This page says what each check is for, how to run it, and what it cannot see.

Run everything locally with:

    python3 code/ci_assert.py && \
    python3 code/label_audit.py --selftest && \
    python3 code/label_audit.py --strict && \
    python3 code/cross_doc.py && \
    python3 code/arxiv_audit.py && \
    python3 code/zip_check.py && \
    python3 code/link_check.py && \
    python3 code/build_diff.py --exact && \
    python3 code/stale_check.py && \
    python3 code/stale_check.py --selftest && \
    python3 code/site_trigger.py --selftest && \
    python3 code/site_guard.py --selftest

## The numbers

| check | protects | run |
|---|---|---|
| `code/ci_assert.py` | 17 published numbers, recomputed from the DepMap files | `python3 code/ci_assert.py` |
| `code/selective_deps.py` | the pancreatic (PAAD) dependency screen the whole comparison rests on | `python3 code/selective_deps.py PAAD` |
| `code/paad_null.py`, `code/luad_null.py` | the permutation nulls behind the p-values | direct |
| `code/subtype_test.py`, `code/cut_test.py`, `code/pan_lineage.py` | subtype ranking, cut robustness, pan-cancer correction | direct |

These are the only checks that would notice the data or an analysis changing. They
download or cache two DepMap matrices (428 MB and 148 MB); the workflow caches both
on the figshare file id.

## The prose

| check | protects | failure it catches |
|---|---|---|
| `code/label_audit.py --strict` | every OncoTree code is named in the document that uses it, and no code is followed by another code's disease word | an ovarian cohort labelled colorectal |
| `code/cross_doc.py` | numbers repeated across documents agree **and sit near the claim they belong to**; the README's page count matches the PDF | a table updated in one file only |
| `code/link_check.py` | every Markdown link and backticked path resolves; bare names must exist or be produced by a script | a renamed script, a stale filename |
| `code/build_diff.py --exact` | both PDF builds contain every word, every figure, and page counts within 3 | a dropped paragraph in the LaTeX build |

`label_audit.py --selftest` runs first: five cases, including one that must fail,
so a broken checker cannot pass everything silently.

## The submissions

| check | protects |
|---|---|
| `code/arxiv_audit.py` | abstract numbers appear in the manuscript; metadata title matches; no invented author email; page count claim; `.tex` carries the title; `.tex` and `AUTHORS.md` agree |
| `arxiv/` staleness step | regenerating the `.tex` from `MANUSCRIPT.md` **and the zip** with `dock/mkzip.py` changes nothing, so both are reproducible |
| `dock/mkzip.py` | the deterministic archive: sorted members, fixed timestamps, same files in gives the same bytes out |
| `code/zip_check.py` | the served archive matches `arxiv/` byte for byte |
| `tex` job | the archive compiles from an empty directory and the PDF has 13 pages, 8 sections, 6 captions, no `??`; `code/check_compiled.py` then compares the rebuild's text with the committed PDF page for page |

## The site

| check | protects |
|---|---|
| `code/stale_check.py` | the published page is exactly what the current sources build; rebuilds in a temp copy of the recorded inputs and compares byte for byte |
| `code/stale_check.py --selftest` | the staleness check catches a page rebuilt from only some of its sources, which the pair guard passes |
| `mksite.py` guard | a renamed `## Which PDF` heading fails the build instead of silently dropping the section |
| `site` job (`code/anchor_test.js`) | every same-page link, at 390 px, lands on its target with no horizontal overflow |
| `mksite.py --inputs` | the site job's trigger list: recorded while the page is built, without writing `docs/`, so a new source is covered without editing either list |
| `code/site_guard.py` | every changed `docs/` file must be explained by its **own** source, and `index.html` **part by part**: editing the corrections block by hand fails even when `SUMMARY.md` changed in the same commit. The part markers must also be complete, unique and in the builder's order |
| `code/site_guard.py --map` | prints the docs-to-source table into the run summary, read from the builder |
| `code/site_trigger.py` | the site job skips the browser unless a page source, `docs/`, the anchor test or the workflow changed; its selftest proves an analysis-only push skips, and an unreadable base runs the test rather than skipping it |
| run-summary self-check | the summary must say `Site tested` or `Site NOT tested`; an empty summary fails the step |
| `code/checks_doc.py` | this guide still names every script the workflow runs |

## The steps by name

The `nulls` job does the analysis — the pancreatic (PAAD) and lung (LUAD) permutation
nulls, the subtype and cut tests — then every document check. The `tex` job compiles
the archive. The `site` job clicks anchors in a browser.

`code/checks_doc.py` fails if this table stops naming a step the workflow runs, so a
renamed step cannot leave the guide pointing at nothing.

Versions, upstream file ids and the paths the checks name live in the workflow's
`env:` block. The cache keys and download URLs read those same values, so a bump is
one line and cannot half-apply.

| job | step |
|---|---|
| nulls | Fetch the gene-effect matrix if not cached |
| nulls | Dependency screen (PAAD) |
| nulls | Permutation null, PAAD |
| nulls | Permutation null, LUAD |
| nulls | Subtype test |
| nulls | Cut test and KEAP1 |
| nulls | Pan-lineage check |
| nulls | Check the published numbers |
| nulls | Documents that repeat a number agree on it |
| nulls | The arXiv package matches the manuscript |
| nulls | The served source archive matches arxiv/ |
| nulls | Every file reference resolves |
| nulls | CHECKS.md still names every check |
| nulls | arxiv/ is not stale against its sources |
| nulls | Both builds contain every word of the manuscript |
| nulls | The label checker itself still works |
| nulls | Disease codes are named in every document |
| nulls | docs/ is not stale against its sources |
| tex | The compiled PDF has the expected shape |
| site | Did the site change? |
| site | The page did not change alone |
| site | Say which source makes each published file |
| site | Click every anchor |

## What none of these see

- **Meaning.** `cross_doc.py` proves a number is near a plausible word, not that
  the sentence is true. The CCOV error was a right number with a wrong label, and
  only reading it caught it.
- **Figure similarity.** Hashes are 16x16 luminance thumbnails; two charts that
  look alike could be swapped under a distance of 30/256.
- **Comments.** `link_check.py` ignores filenames mentioned only in comments, by
  design; it also ignores bare data files that no script mentions.
- **Formatting.** `check_compiled.py` counts pages and captions. An ugly page break
  passes.
- **The author.** Blank by design. `upload.sh` refuses until a human fills
  `AUTHORS.md`; nothing can invent it.

## When a check fails

1. Read the message; each one names the document and the token.
2. Fix the document, not the check. If the check is wrong, fix the check and say
   why in the commit.
3. Rebuild what depends on it: `python3 dock/mksite.py` for the site,
   `python3 dock/mktex.py && tools/tectonic -X compile arxiv/luad-uxs1-screen.tex`
   then `python3 dock/mkzip.py` for the package.
