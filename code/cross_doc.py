#!/usr/bin/env python3
"""Check the numbers that appear in more than one document, in context.

Presence alone is not enough: a number can be present and attached to the wrong
claim. Each check therefore gives the spellings it accepts *and* the words that
must sit near an occurrence. A number 500 characters away from anything that
identifies it does not count.

ci_assert.py checks numbers against the data. This checks the prose against
itself, and the manuscript's page count against the README.

    python3 cross_doc.py
"""
import os
import re
import sys

import pymupdf

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WINDOW = 180

# (label, accepted spellings, documents, words that must appear near a hit)
CHECKS = [
    ("lineage family-wise p", ["0.067"],
     ["MANUSCRIPT.md", "CORRECTIONS.md", "RETROSPECTIVE.md"],
     ["family", "lineage", "selectiv"]),
    ("biomarker p", ["0.001"],
     ["MANUSCRIPT.md", "CORRECTIONS.md", "RETROSPECTIVE.md"],
     ["UGDH", "tertile", "subset", "biomarker"]),
    ("UGDH rho", ["-0.591", "0.591"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"],
     ["rho", "UGDH", "correlat"]),
    ("survival hazard ratio", ["0.90"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"],
     ["hazard", "HR", "Cox", "adjusted"]),
    ("survival p", ["p = 0.52"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"],
     ["survival", "hazard", "HR", "TCGA"]),
    ("decoy fraction", ["36/36", "36 of 36"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md", "RETROSPECTIVE.md"],
     ["decoy"]),
    ("decoy p", ["0.027"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md", "RETROSPECTIVE.md"],
     ["decoy"]),
    ("natural-product hit rate", ["4.8%"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md"],
     ["natural"]),
    ("random-drug hit rate", ["5.7%"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md"],
     ["random"]),
    ("footprint size", ["19-residue", "19 residues"],
     ["MANUSCRIPT.md", "SCREEN-FAILED.md"],
     ["pocket", "footprint", "residue"]),
    ("dependency fraction", ["55%"],
     ["MANUSCRIPT.md", "RETROSPECTIVE.md"],
     ["dependent", "cross", "lines"]),
]

# The headline was narrowed. An unquoted statement of the old one is a failure.
FORBIDDEN = [
    ("old headline without the subset",
     re.compile(r'(?<!")(?<!“)UXS1 is a LUAD dependency(?!")(?!”)'),
     ["MANUSCRIPT.md", "README.md", "SUMMARY.md", "RETROSPECTIVE.md",
      "SCREEN-FAILED.md"]),
]


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def in_context(txt, spelling, near):
    """True if some occurrence of spelling has one of `near` within WINDOW chars."""
    low = txt.lower()
    start = 0
    while True:
        i = low.find(spelling.lower(), start)
        if i < 0:
            return False
        window = low[max(0, i - WINDOW):i + len(spelling) + WINDOW]
        if any(n.lower() in window for n in near):
            return True
        start = i + 1


def main():
    fails = 0
    for label, spellings, docs, near in CHECKS:
        for name in docs:
            txt = read(name)
            if not any(in_context(txt, s, near) for s in spellings):
                print(f"FAIL {label}: {name} has no {spellings} near {near}")
                fails += 1
    print(f"cross-document numbers: {len(CHECKS)} checks, "
          f"{len(CHECKS) - fails} agree in context")

    for label, pattern, docs in FORBIDDEN:
        for name in docs:
            for m in pattern.finditer(read(name)):
                print(f"FAIL {label}: {name}: '{m.group(0)}'")
                fails += 1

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
