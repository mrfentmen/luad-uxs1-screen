# Corrections

Last change: 2026-12-13

Every error found after a document was written, what it was, and what it says now.
Newest first. Nothing here was found by a reviewer; each one was found by checking
a claim against the file it came from, which is the only reason a list this long
exists.

## 2026-12-13 — the cancer-type ranking labelled CCOV "colorectal"

**Wrong:** the manuscript ranked cancer types and wrote "LUAD -0.633, then breast
-0.603, colorectal -0.597, and IDC -0.580". CCOV is ovarian epithelial tumour, and
IDC is breast — so the sentence listed breast twice and produced a colorectal
result that was never measured.

**Now:** "BRCA -0.603, CCOV (ovarian) -0.597, and IDC (also breast) -0.580". The
manuscript was rebuilt and the PDF checked for the string. This one was found by a
consistency pass, not by the CI.

## 2026-12-13 — the audited paper was never named

**Wrong:** documents called it "a 2026 paper". That is the difference between an
audit and an accusation — a reader cannot check an unnamed source.

**Now:** Sui et al., *Advanced Science* 2026, DOI 10.1002/advs.202510542, named in
`EVIDENCE-AUDIT.md`, `PROPOSAL.md` and the outreach letter.

## 2026-12-13 — the copy-number split was degenerate

**Wrong:** the first version split UGDH copy number at the tertiles and reported 30
lines in the low group and 29 in the high group — out of 40. Absolute copy number
is discrete, most lines sit at exactly 2–3 copies, so the tertile boundary *is* the
mode and "≤ q" swept in three quarters of the data.

**Now:** a fixed threshold at 2.5 copies, with the distribution printed next to the
result. The conclusion did not change: copy number carries no dependency signal
(rho −0.053, p 0.75).

## 2026-12-13 — the PAAD (pancreatic) null report printed the wrong thing

**Wrong:** the summary line read "family-wise p (best of all ACOX1 genes per
shuffle)" because the candidate loop reused the variable holding the gene count.
`ACOX1` is a gene name, not a count.

**Now:** the report reads "best of all 17916 genes". The numbers never changed;
only the label did. The PDF was rebuilt afterwards.

## Earlier — the headline claim was worded more strongly than the data

**Wrong:** early drafts said "UXS1 is a LUAD dependency". The family-wise shuffle
test puts that at p = 0.067, which is marginal.

**Now:** "UXS1 is a dependency in UGDH-high LUAD" (lung adenocarcinoma,
p = 0.001). This was not an
arithmetic error, it was an error of wording, and it is the correction that changed
the conclusion of the paper.

## 2026-12-13 — checked and found correct: IHCH

The model table's *primary disease* field calls every IHCH model "Intraductal
Papillary Neoplasm of the Bile Duct", which looks like a mislabel. It is not: the
*subtype* field says Intrahepatic Cholangiocarcinoma for all 31 models, and the
lines are HuH28 and HuCCT1, both cholangiocarcinoma. No change made. Recorded here
because the next person to grep that field will think they found something.

## How these were found

Not by a test suite. By:

1. `code/ci_assert.py` — 17 published numbers asserted on every push.
2. A consistency grep for claims that had moved (page counts, "not done here",
   "24Q4, not 26Q3", disease names).
3. Reading the output of every script before quoting it in a document.

The third one is the only reason the CCOV error was caught. No automated check
would have flagged it, because the number was right and the label was wrong.
