#!/usr/bin/env python3
"""Check the arXiv package against the manuscript it claims to be.

The package has four files that can drift: the abstract, the metadata, the README's
claims about the PDF, and the .tex. Each is checked against MANUSCRIPT.md or the
built PDF, because a submission whose abstract disagrees with its paper is the
same failure the paper is about, one step closer to publication.

    python3 arxiv_audit.py
"""
import os
import re
import sys

import pymupdf

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PKG = os.path.join(ROOT, "arxiv")


def read(name, base=PKG):
    with open(os.path.join(base, name), encoding="utf-8") as fh:
        return fh.read()


def main():
    fails = 0
    ms = read("MANUSCRIPT.md", ROOT)

    # 1. Every number in the abstract must appear in the manuscript.
    abstract = read("abstract.txt")
    numbers = set(re.findall(r"\b\d+(?:[.,]\d+)?(?:e-?\d+)?\b", abstract))
    ignore = {"1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "2023", "2026"}
    missing = [n for n in sorted(numbers - ignore) if n not in ms]
    if missing:
        print(f"FAIL abstract numbers absent from MANUSCRIPT.md: {missing}")
        fails += 1
    else:
        print(f"abstract: {len(numbers - ignore)} numbers all appear in the manuscript")

    # 2. The title in the metadata must be the manuscript's title.
    title = re.search(r"^#\s+(.+)$", ms, re.M).group(1).strip()
    meta = read("metadata.txt")
    flat_title = " ".join(meta.split("Title:")[1].split("Author:")[0].split())
    if " ".join(title.split()) not in flat_title:
        print("FAIL metadata title is not the manuscript title")
        fails += 1
    else:
        print("metadata: title matches the manuscript")

    # 3. No invented author.
    if re.search(r"^\s*Author:\s*\S+@", meta, re.M):
        print("FAIL metadata appears to invent an author email")
        fails += 1
    else:
        print("metadata: author field still asks to be filled in")

    # 4. README claims about the PDF.
    pdf_path = os.path.join(PKG, "luad-uxs1-screen.pdf")
    if os.path.exists(pdf_path):
        doc = pymupdf.open(pdf_path)
        pages, figs = doc.page_count, 0
        text = "".join(p.get_text() for p in doc)
        # Count figure captions rather than images: the PDF embeds each once.
        figs = len(re.findall(r"Figure \d+\.", text))
        readme = read("README.md")
        m = re.search(r"(\d+)[ -]pages?", readme)
        claimed = int(m.group(1)) if m else None
        if claimed and pages != claimed:
            print(f"FAIL README calls the PDF {claimed} pages, it has {pages}")
            fails += 1
        else:
            print(f"package PDF: {pages} pages, {figs} figure captions")
    else:
        print("FAIL arxiv/luad-uxs1-screen.pdf missing")
        fails += 1

    # 5. The cover letter must exist and name the category and §7.
    letter_path = os.path.join(PKG, "cover-letter.txt")
    if not os.path.exists(letter_path):
        print("FAIL arxiv/cover-letter.txt missing")
        fails += 1
    else:
        letter = open(letter_path, encoding="utf-8").read()
        if "q-bio.QM" not in letter or "corrections" not in letter.lower():
            print("FAIL cover letter does not name the category and the corrections")
            fails += 1
        else:
            print("cover letter: category named, corrections explained")

    # 6. The .tex must exist and carry the title.
    tex_path = os.path.join(PKG, "luad-uxs1-screen.tex")
    if not os.path.exists(tex_path):
        print("FAIL arxiv/luad-uxs1-screen.tex missing (run dock/mktex.py)")
        fails += 1
    else:
        tex = open(tex_path, encoding="utf-8").read()
        key = " ".join(title.split())[:40]
        if key not in " ".join(tex.split()):
            print("FAIL .tex title does not match the manuscript")
            fails += 1
        else:
            marker = chr(92) + "input{"
            inputs = [ln.split("{", 1)[1].rstrip("}")
                      for ln in tex.splitlines() if ln.startswith(marker)]
            absent = [p for p in inputs
                      if not os.path.exists(os.path.join(PKG, p + ".tex"))]
            n_sec = 0
            for p in inputs:
                fp = os.path.join(PKG, p + ".tex")
                if os.path.exists(fp):
                    n_sec += open(fp, encoding="utf-8").read().count(
                        chr(92) + "section")
            if absent:
                print(f"FAIL .tex inputs missing files: {absent}")
                fails += 1
            else:
                print(f"latex: {len(inputs)} section files, {n_sec} sections, "
                      f"title matches")
            # The \author line must reflect AUTHORS.md, either the placeholder or
            # the real name. A silent divergence means someone filled one file.
            authors = open(os.path.join(ROOT, "AUTHORS.md"), encoding="utf-8").read()
            m_name = re.search(r"^\s*Name:\s*(.+)$", authors, re.M)
            name = m_name.group(1).strip() if m_name else "TODO"
            tex_author = re.search(r"\\author\{(.+?)\}", tex, re.S)
            body = tex_author.group(1) if tex_author else ""
            if "TODO" in name:
                if "Author to be supplied" not in body:
                    print("FAIL .tex names an author while AUTHORS.md is still TODO")
                    fails += 1
                else:
                    print("author: placeholder in both, as AUTHORS.md is unfilled")
            elif name not in body:
                print(f"FAIL .tex author does not match AUTHORS.md ({name})")
                fails += 1
            else:
                print(f"author: {name} in both AUTHORS.md and the .tex")

    if fails:
        print(f"\n{fails} package failure(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
