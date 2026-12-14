#!/usr/bin/env python3
"""Sanity-check a compiled LaTeX PDF.

Used by CI after building the source archive from scratch, and runnable by hand on
the packaged PDF. It cannot judge typesetting; it checks the things a broken build
gets wrong: a page count that collapsed, a missing section, an unresolved
cross-reference ("??"), a figure caption that never printed.

    python3 check_compiled.py arxiv/luad-uxs1-screen.pdf
"""
import sys

import pymupdf

EXPECTED_PAGES = 13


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

    print(f"{path}: {doc.page_count} pages, {captions} figure captions, "
          f"{fails} problem(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
