#!/usr/bin/env python3
"""Check that the file references a document makes actually resolve.

What counts:
  [text](target)          a Markdown link (always checked)
  `path/to/file.ext`      a backticked path with a recognised extension

What does not:
  commands (`python3 dock/mktex.py`), globs, URLs, anchors, bare script names
  without a directory (`chem_alerts.py` means dock/chem_alerts.py to a reader and
  to nothing else), and generated artifacts that live under data/ or out/.

Resolution tries the document's own directory, the repo root, and dock/, code/,
arxiv/ - the four places these documents talk about. A path that resolves in none
of them and carries a known extension is a broken reference.

    python3 link_check.py
"""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EXT = (".md", ".pdf", ".txt", ".py", ".sh", ".csv", ".png", ".json", ".zip",
       ".yml", ".html", ".docx")
BACKTICK = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
PREFIXES = ("", "dock", "code", "arxiv")


def strip_repo(p):
    p = p.strip()
    while p.startswith("./"):
        p = p[2:]
    if p.startswith("luad-research/"):
        p = p[len("luad-research/"):]
    return p


def resolves(p, base):
    cands = [os.path.join(base, p), os.path.join(ROOT, p)]
    for prefix in PREFIXES[1:]:
        cands.append(os.path.join(ROOT, prefix, p))
    for prefix in ("depmap", "tcga", "cptac"):
        cands.append(os.path.join(ROOT, "dock", prefix, p))
    return any(os.path.exists(c) for c in cands)


def is_path(tok):
    tok = tok.strip()
    if not tok or " " in tok or tok.startswith(("http", "#", "mailto:", "{")):
        return False
    if any(c in tok for c in "*<>{}|"):
        return False
    base = tok.split("#")[0].rstrip("/")
    if not base or not base.lower().endswith(EXT):
        return False
    # A bare filename with a data extension is contextual ("Model.csv" lives in
    # dock/depmap and means that to a reader). Documents are checked anywhere.
    if "/" not in base and not base.lower().endswith((".md", ".pdf", ".txt", ".zip")):
        return False
    return True


def main():
    checked = fails = 0
    docs = sorted(glob.glob(os.path.join(ROOT, "*.md")))
    docs += sorted(glob.glob(os.path.join(ROOT, "arxiv", "*.md")))

    for doc in docs:
        base = os.path.dirname(doc)
        rel_doc = os.path.relpath(doc, ROOT)
        text = open(doc, encoding="utf-8").read()
        refs = []
        for m in LINK.finditer(text):
            t = m.group(1)
            if not t.startswith(("http", "#", "mailto:")):
                refs.append(("link", t))
        for m in BACKTICK.finditer(text):
            if is_path(m.group(1)):
                refs.append(("path", m.group(1)))
        for kind, t in refs:
            p = strip_repo(t.split("#")[0].rstrip("/"))
            if not p:
                continue
            checked += 1
            if not resolves(p, base):
                print(f"MISSING {rel_doc}: {t}  ({kind})")
                fails += 1

    index = os.path.join(ROOT, "docs", "index.html")
    if os.path.exists(index):
        html = open(index, encoding="utf-8").read()
        for m in re.finditer(r'(?:href|src)="([^"]+)"', html):
            t = m.group(1)
            if t.startswith(("http", "#", "data:", "mailto:")):
                continue
            checked += 1
            if not os.path.exists(os.path.join(ROOT, "docs", t.split("#")[0])):
                print(f"MISSING docs/index.html: {t}")
                fails += 1

    print(f"references checked: {checked}, missing: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
