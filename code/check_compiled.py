#!/usr/bin/env python3
"""Sanity-check a compiled LaTeX PDF.

Used by CI after building the source archive from scratch, and runnable by hand on
the packaged PDF. It cannot judge typesetting; it checks the things a broken build
gets wrong: a page count that collapsed, a missing section, an unresolved
cross-reference ("??"), a figure caption that never printed. When the path is a
fresh build, it also compares that build's text with the committed PDF, page for
page: the archive has to say what the paper says. Bytes are not compared because
two runs of the same source carry different creation dates.

    python3 check_compiled.py arxiv/luad-uxs1-screen.pdf
"""
import os
import sys

import pymupdf

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PUBLISHED = os.path.join(ROOT, "arxiv", "luad-uxs1-screen.pdf")
EXPECTED_PAGES = 13


def page_text(path):
    """One whitespace-flattened string per page."""
    doc = pymupdf.open(path)
    return [" ".join(page.get_text().split()) for page in doc]


def compare_rebuilt(rebuilt, published):
    """Fail when the rebuild and the committed PDF do not say the same words."""
    a, b = page_text(rebuilt), page_text(published)
    if len(a) != len(b):
        print(f"FAIL rebuilt PDF has {len(a)} pages, the committed one {len(b)}")
        return 1
    for number, (new, old) in enumerate(zip(a, b), 1):
        if new == old:
            continue
        at = next((i for i in range(min(len(new), len(old))) if new[i] != old[i]),
                  min(len(new), len(old)))
        print(f"FAIL page {number} differs from the committed PDF at character {at}:")
        print(f"  rebuilt:   ...{new[max(0, at - 30):at + 30]!r}")
        print(f"  committed: ...{old[max(0, at - 30):at + 30]!r}")
        return 1
    print(f"rebuilt PDF matches the committed PDF word for word ({len(a)} pages)")
    return 0


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "arxiv/luad-uxs1-screen.pdf"
    doc = pymupdf.open(path)
    text = "".join(p.get_text() for p in doc)
    fails = 0

    if doc.page_count != EXPECTED_PAGES:
        print(f"FAIL pages: {doc.page_count}, expected {EXPECTED_PAGES}")
        fails += 1
    for section in ("Abstract", "Introduction", "Results", "Discussion",
                    "Methods", "Limitations", "Corrections", "References"):
        if section not in text:
            print(f"FAIL section missing: {section}")
            fails += 1
    captions = text.count("Figure ") - text.count("Figure S")
    if captions < 6:
        print(f"FAIL figure captions: found {captions}, expected 6")
        fails += 1
    if "??" in text:
        print("FAIL unresolved cross-reference (??) in the PDF")
        fails += 1

    if os.path.abspath(path) != PUBLISHED and os.path.exists(PUBLISHED):
        fails += compare_rebuilt(path, PUBLISHED)

    print(f"{path}: {doc.page_count} pages, {captions} figure captions, "
          f"{fails} problem(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
