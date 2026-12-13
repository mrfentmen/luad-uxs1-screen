#!/usr/bin/env python3
"""Check that documents which repeat a number agree on it.

ci_assert.py checks numbers against the data. This checks them against the other
documents, which is a different failure: the analysis is right, the text was
updated in one place and not the other, and a reader who only reads the summary
gets the old story.

Each check is a set of acceptable spellings and the documents that must contain
one of them. A miss is a failed check, not a warning.

    python3 cross_doc.py
"""
import os
import re
import sys

import pymupdf

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

CHECKS = [
    ("lineage family-wise p", ["0.067"],
     ["MANUSCRIPT.md", "CORRECTIONS.md", "RETROSPECTIVE.md"]),
    ("biomarker p", ["0.001"],
     ["MANUSCRIPT.md", "CORRECTIONS.md", "RETROSPECTIVE.md"]),
    ("UGDH rho", ["-0.591", "0.591"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"]),
    ("survival hazard ratio", ["0.90"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"]),
    ("survival p", ["p = 0.52"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"]),
    ("decoy fraction", ["36/36", "36 of 36"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md", "RETROSPECTIVE.md"]),
    ("decoy p", ["0.027"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md", "RETROSPECTIVE.md"]),
    ("natural-product hit rate", ["4.8%"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md"]),
    ("random-drug hit rate", ["5.7%"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md"]),
    ("footprint size", ["19-residue", "19 residues"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md"]),
    ("dependency fraction", ["55%"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"]),
]

# The headline was narrowed. No document may state the old one unqualified.
FORBIDDEN = [
    ("old headline without the subset",
     re.compile(r'(?<!")UXS1 is a LUAD dependency(?!")'),
     ["MANUSCRIPT.md", "README.md", "SUMMARY.md", "RETROSPECTIVE.md",
      "SCREEN-FAILED.md"]),
]


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def main():
    fails = 0
    for label, spellings, docs in CHECKS:
        for name in docs:
            txt = read(name)
            if not any(s in txt for s in spellings):
                print(f"FAIL {label}: {name} has none of {spellings}")
                fails += 1
    print(f"cross-document numbers: {len(CHECKS)} checks, "
          f"{len(CHECKS) - fails} agree")

    for label, pattern, docs in FORBIDDEN:
        for name in docs:
            for m in pattern.finditer(read(name)):
                print(f"FAIL {label}: {name}: '{m.group(0)}'")
                fails += 1

    # The README advertises a page count. Count it.
    pdf = os.path.join(ROOT, "MANUSCRIPT.pdf")
    if os.path.exists(pdf):
        pages = pymupdf.open(pdf).page_count
        want = re.search(r"MANUSCRIPT\.pdf` \| the whole thing, (\d+) pages",
                         read("README.md"))
        if want and int(want.group(1)) != pages:
            print(f"FAIL page count: README says {want.group(1)}, "
                  f"PDF has {pages}")
            fails += 1
        else:
            print(f"page count: README and the PDF agree ({pages})")

    if fails:
        print(f"\n{fails} cross-document failure(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
