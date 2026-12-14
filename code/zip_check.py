#!/usr/bin/env python3
"""Check that the served source archive matches the source tree.

The zip on the site is what a reader downloads to rebuild the paper. If it drifts
from arxiv/ - a section edited after the archive was made, a figure added, a file
missing - the download silently stops matching the manuscript.

Compiling the archive needs TeX, which CI does not install, so this compares
contents byte for byte instead. That catches drift; it does not prove the archive
compiles (done by hand, see arxiv/README.md).

    python3 zip_check.py
"""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PKG = os.path.join(ROOT, "arxiv")
ZIP = os.path.join(PKG, "luad-uxs1-screen-source.zip")


def expected():
    rel = {}
    for name in ("luad-uxs1-screen.tex", "abstract.txt", "metadata.txt",
                 "cover-letter.txt"):
        p = os.path.join(PKG, name)
        if os.path.exists(p):
            rel[name] = p
    for sub in ("sections", "figures"):
        d = os.path.join(PKG, sub)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                p = os.path.join(d, f)
                if os.path.isfile(p) and not f.startswith("."):
                    rel[f"{sub}/{f}"] = p
    return rel


def main():
    if not os.path.exists(ZIP):
        print("FAIL arxiv source archive missing (run dock/mkzip.py)")
        return 1

    want = expected()
    fails = 0
    with zipfile.ZipFile(ZIP) as z:
        have = {n for n in z.namelist() if not n.endswith("/")}
        missing = sorted(set(want) - have)
        extra = sorted(have - set(want))
        if missing:
            print(f"FAIL zip is missing: {missing}")
            fails += 1
        if extra:
            print(f"FAIL zip has files not in arxiv/: {extra}")
            fails += 1
        for name, path in sorted(want.items()):
            if name not in have:
                continue
            a = hashlib.sha256(z.read(name)).hexdigest()
            b = hashlib.sha256(open(path, "rb").read()).hexdigest()
            if a != b:
                print(f"FAIL zip content differs: {name}")
                fails += 1
    print(f"zip: {len(have)} files checked against arxiv/, {fails} problem(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
