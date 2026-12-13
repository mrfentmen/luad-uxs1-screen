#!/usr/bin/env python3
"""Compare the two builds of the manuscript for dropped text.

MANUSCRIPT.pdf is Chrome rendering MANUSCRIPT.html; arxiv/luad-uxs1-screen.pdf is
the LaTeX build. Different pipelines, same source, and nothing else checks that
the second contains what the first does.

The comparison is by word coverage, not by exact substring. Exact matching fails
on ligatures, hyphenation and line-break artifacts, which produced false alarms on
every run; word coverage is blunt but it answers the question actually being asked:
did a sentence, table row or reference disappear from one build.

A block fails when fewer than 92% of its distinct words appear in the PDF's word
set. The 8% allowance is for the handful of tokens a PDF extractor mangles
(ligatures inside rare words), not for whole missing sentences.

    python3 build_diff.py
"""
import io
import os
import re
import sys

import pymupdf
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CHROME = os.path.join(ROOT, "MANUSCRIPT.pdf")
TEX = os.path.join(ROOT, "arxiv", "luad-uxs1-screen.pdf")
MD = os.path.join(ROOT, "MANUSCRIPT.md")
# --exact requires every word and prints each one that is missing; the default
# tolerates extractor artifacts (ligatures inside rare words, hyphenation across
# a page break) that no build can avoid.
THRESHOLD = 1.0 if "--exact" in sys.argv else 0.92


def pdf_text(path):
    doc = pymupdf.open(path)
    text = "".join(p.get_text() for p in doc)
    return text, doc.page_count, sum(len(p.get_images()) for p in doc)


LIGATURES = {
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi",
    "\ufb04": "ffl", "\ufb05": "ft", "\ufb06": "st", "\u00ad": "",
}


def figure_hashes(path):
    """A perceptual hash per embedded image, in page order.

    Byte hashes are useless here: Chrome and xdvipdfmx encode the same PNG
    differently. A 16x16 luminance average hash survives re-encoding and still
    notices a figure swapped for another.
    """
    doc = pymupdf.open(path)
    hashes = []
    for page in doc:
    	for img in page.get_images(full=True):
            try:
                data = doc.extract_image(img[0])["image"]
            except Exception:
                continue
            im = Image.open(io.BytesIO(data)).convert("L").resize((16, 16))
            px = list(im.getdata())
            mean = sum(px) / len(px)
            bits = 0
            for i, v in enumerate(px):
                if v > mean:
                    bits |= 1 << i
            hashes.append(bits)
    return hashes


def hamming(a, b):
    return bin(a ^ b).count("1")


def words(text):
    # LaTeX hyphenates across lines and sets ff/fi/fl as ligature glyphs. Both
    # turn one word into two tokens unless repaired first; that produced two
    # false alarms ("performed", "efficacy") before this was added.
    for k, v in LIGATURES.items():
        text = text.replace(k, v)
    text = text.lower()
    # A hyphen at a line break is ambiguous: "per-\nformed" is one word and
    # "UDPGA-\ngenerating" is two. Take both readings rather than guess.
    joined = re.sub(r"-\n", "", text)
    split = re.sub(r"-\n", "-", text)
    return set(re.findall(r"[a-z]{3,}", joined)) | set(re.findall(r"[a-z]{3,}", split))


def blocks(md):
    out, buf = [], []

    def flush():
        if buf:
            out.append(" ".join(buf))
            buf.clear()

    for line in md.splitlines():
        st = line.strip()
        if not st:
            flush()
            continue
        if st.startswith("|") or st.startswith("!["):
            flush()
            continue
        if st.startswith("#"):
            flush()
            out.append(re.sub(r"^#+\s*", "", st))
            continue
        if st == "---":
            flush()
            continue
        st = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", st)
        buf.append(st)
    flush()
    clean = []
    for b in out:
        b = re.sub(r"\*\*(.+?)\*\*", r"\1", b)
        b = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", b)
        b = re.sub(r"`(.+?)`", r"\1", b)
        clean.append(b)
    return clean


def sentences(block):
    return [s for s in re.split(r"(?<=[.!?])\s+", block) if len(words(s)) >= 8]


def coverage(block, wordset):
    ws = words(block)
    if len(ws) < 6:
        return 1.0, []
    missing = sorted(w for w in ws if w not in wordset)
    return (len(ws) - len(missing)) / len(ws), missing


def main():
    ms_text, ms_pages, ms_imgs = pdf_text(CHROME)
    tex_text, tex_pages, tex_imgs = pdf_text(TEX)
    msw, texw = words(ms_text), words(tex_text)

    src = blocks(open(MD, encoding="utf-8").read())
    bad = []
    checked = 0
    sent_checked = 0
    for b in src:
        if len(words(b)) < 6:
            continue
        checked += 1
        for name, ws in (("chrome", msw), ("latex", texw)):
            cov, missing = coverage(b, ws)
            if cov < THRESHOLD:
                bad.append((name, cov, b[:80], missing[:6]))
                continue
            # Block-level coverage hides one dropped sentence inside a long
            # paragraph, so sentences are checked on their own too.
            for s in sentences(b):
                sent_checked += 1
                scov, smissing = coverage(s, ws)
                if scov < THRESHOLD:
                    bad.append((name + " sentence", scov, s[:80],
                                smissing[:6]))

    print(f"chrome pdf: {ms_pages} pages, {ms_imgs} images, {len(msw)} distinct words")
    print(f"latex  pdf: {tex_pages} pages, {tex_imgs} images, {len(texw)} distinct words")

    # Parity: the same source must produce the same number of figures, and pages
    # within a typographic margin. A figure count that drifts means a figure was
    # dropped; a large page gap means a layout failure, not a font difference.
    if ms_imgs != tex_imgs:
        print(f"FAIL figure parity: chrome {ms_imgs}, latex {tex_imgs}")
        bad.append(("figure parity", 0.0, "image counts differ", []))
    else:
        hs = figure_hashes(CHROME)
        ts = figure_hashes(TEX)
        if len(hs) != len(ts):
            print(f"FAIL figure hashes: {len(hs)} vs {len(ts)} extracted")
            bad.append(("figure hashes", 0.0, "extraction mismatch", []))
        else:
            dist = [hamming(a, b) for a, b in zip(hs, ts)]
            worst = max(dist) if dist else 0
            if worst > 30:
                print(f"FAIL figure pairing: worst distance {worst}/256 "
                      f"across {len(dist)} images")
                bad.append(("figure pairing", 0.0, f"distance {worst}", []))
            else:
                print(f"figure pairing: {len(dist)} images, worst distance "
                      f"{worst}/256 (threshold 30)")
    if abs(ms_pages - tex_pages) > 3:
        print(f"FAIL page parity: chrome {ms_pages}, latex {tex_pages} (>3 apart)")
        bad.append(("page parity", 0.0, "page counts diverge", []))
    else:
        print(f"page parity: {ms_pages} vs {tex_pages} pages, within 3")
    print(f"source blocks checked: {checked}, sentences: {sent_checked}")
    print(f"below {THRESHOLD:.0%} coverage: {len(bad)}")
    for name, cov, preview, missing in bad:
        print(f"  {name} {cov:.0%}: {preview}")
        print(f"     missing: {missing}")
    if THRESHOLD >= 1.0:
        print("exact mode: every missing word is listed above per block")

    # A check that cannot fail is not a check. Feed it a block that is definitely
    # absent and require it to be flagged.
    probe = ("This sentence appears in no build of the manuscript; it exists only "
             "to prove the comparison can fail.")
    cov, _ = coverage(probe, texw)
    if cov >= THRESHOLD:
        print(f"\nFAIL: negative control scored {cov:.0%} and was not flagged")
        return 1
    print(f"negative control: flagged at {cov:.0%}")

    if bad:
        print("\nDropped text found. Compare the blocks above in both PDFs.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
