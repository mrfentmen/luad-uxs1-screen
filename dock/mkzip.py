#!/usr/bin/env python3
"""Package the arXiv source tree into a zip the site can serve.

Deterministic on purpose: fixed timestamps and sorted entries, so rebuilding the
archive does not change its bytes and the docs-staleness check stays meaningful.

    python3 mkzip.py
"""
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PKG = os.path.join(ROOT, "arxiv")
OUT = os.path.join(PKG, "luad-uxs1-screen-source.zip")
DATE = (2026, 12, 13, 0, 0, 0)

MEMBERS = ["luad-uxs1-screen.tex", "abstract.txt", "metadata.txt",
           "cover-letter.txt"]


def collect():
    rel = []
    for name in MEMBERS:
        p = os.path.join(PKG, name)
        if os.path.exists(p):
            rel.append((name, p))
    for sub in ("sections", "figures"):
        d = os.path.join(PKG, sub)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                p = os.path.join(d, f)
                if os.path.isfile(p) and not f.startswith("."):
                    rel.append((f"{sub}/{f}", p))
    return sorted(rel, key=lambda t: t[0])


def main():
    members = collect()
    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, path in members:
            info = zipfile.ZipInfo(arc, date_time=DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(path, "rb") as fh:
                z.writestr(info, fh.read())
    size = os.path.getsize(OUT)
    print(f"wrote {OUT}  ({len(members)} files, {size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
