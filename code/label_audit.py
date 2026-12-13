#!/usr/bin/env python3
"""Check that every disease code used in the documents is named correctly.

The CCOV error survived because a number was right and its label was wrong, and no
test can catch that. What a test *can* catch is the next one: a code appears in a
document and the disease word that should accompany it does not.

This reads the model table for the official lineage, primary disease and subtype
of every OncoTree code mentioned in the Markdown, then checks that each document
mentions at least one expected disease word for that code. It cannot tell whether
the word is attached to the right number, so it is a prompt for a human, not a
proof.

    python3 label_audit.py
"""
import glob
import os
import re
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "out")

# Words that must appear in a document that uses the code. Deliberately loose:
# the point is to catch "CCOV + colorectal", not to police prose.
EXPECT = {
    "LUAD": ["lung"],
    "LUSC": ["lung", "squamous"],
    "SCLC": ["lung", "small cell"],
    "NSCLC": ["lung"],
    "BRCA": ["breast"],
    "IDC": ["breast"],
    "CCOV": ["ovarian"],
    "IHCH": ["cholangio", "bile"],
    "EHCH": ["cholangio", "bile"],
    "COAD": ["colorectal", "colon"],
    "PAAD": ["pancrea"],
    "STAD": ["gastro", "stomach", "esopha"],
    "MEL": ["melanoma"],
    "GB": ["glioblastoma"],
    "HCC": ["hepatocellular", "liver"],
    "AML": ["myeloid", "leukemia"],
    "DLBCLNOS": ["lymphoma", "b-cell"],
}


PAIR_RE = re.compile(r"\b([A-Z][A-Z0-9]{2,9})\s*(?:\(([^)]{2,45})\)|\s+([a-z][a-z-]{2,22})\b)")


def bad_pairs(text):
    """Find a code followed by another code's disease word.

    "CCOV (colorectal)" is the error this looks for: a right code with a wrong
    label. A parenthetical or a single following word is checked; table rows are
    skipped because a table lists many codes under one heading.
    """
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            continue
        for m in PAIR_RE.finditer(line):
            code, paren, word = m.group(1), m.group(2), m.group(3)
            if code not in EXPECT:
                continue
            phrase = (paren or word or "").lower()
            own = EXPECT[code]
            if not phrase or any(w in phrase for w in own):
                continue
            for other, words in EXPECT.items():
                if other == code:
                    continue
                if any(w in phrase for w in words):
                    out.append(f"{code} labelled '{paren or word}' "
                               f"({other} is '{words[0]}')")
                    break
    return out


def main():
    strict = "--strict" in sys.argv
    if "--selftest" in sys.argv:
        cases = [
            ("CCOV (colorectal)", True),
            ("CCOV (ovarian)", False),
            ("IHCH (intrahepatic cholangiocarcinoma)", False),
            ("LUAD lung adenocarcinoma", False),
            ("| CCOV | colorectal |", False),
        ]
        bad = 0
        for text, want in cases:
            got = bool(bad_pairs(text))
            print(f"{'ok ' if got == want else 'FAIL'} {text!r} -> {got}")
            bad += got != want
        print(f"selftest: {len(cases) - bad}/{len(cases)} passed")
        return 1 if bad else 0
    m = pd.read_csv(os.path.join(DATA, "Model_24Q4.csv"), low_memory=False)
    sub = m.dropna(subset=["OncotreeCode"])
    info = {}
    for code, g in sub.groupby("OncotreeCode"):
        info[code] = {
            "lineage": g["OncotreeLineage"].dropna().iloc[0]
            if g["OncotreeLineage"].notna().any() else "?",
            "primary": g["OncotreePrimaryDisease"].dropna().iloc[0]
            if g["OncotreePrimaryDisease"].notna().any() else "?",
            "subtype": g["OncotreeSubtype"].dropna().iloc[0]
            if g["OncotreeSubtype"].notna().any() else "?",
            "n": len(g),
        }

    lines = ["Disease-code audit", ""]
    flags = []
    pair_flags = []
    for path in sorted(glob.glob(os.path.join(ROOT, "*.md"))):
        name = os.path.basename(path)
        txt = open(path, encoding="utf-8").read()
        # Strip code spans and fenced blocks: `paad_null.py` is not a disease
        # mention. Also require the token not to be a cell-line prefix, because
        # HCC-827 is a LUAD line and would otherwise read as hepatocellular.
        scan = re.sub(r"```.*?```", " ", txt, flags=re.S)
        scan = re.sub(r"`[^`\n]+`", " ", scan)
        low = scan.lower()
        used = sorted({c for c in re.findall(r"\b[A-Z][A-Z0-9]{2,9}\b(?![\w-])",
                                            scan)
                       if c in info})
        if not used:
            continue
        lines.append(f"## {name}")
        lines.append("")
        for b in bad_pairs(scan):
            pair_flags.append(f"{name}: {b}")
        lines.append("| code | n | lineage | primary disease | subtype |")
        lines.append("|---|---:|---|---|---|")
        for c in used:
            d = info[c]
            lines.append(f"| {c} | {d['n']} | {d['lineage'][:22]} | "
                         f"{d['primary'][:38]} | {d['subtype'][:34]} |")
            want = EXPECT.get(c)
            if want and not any(w in low for w in want):
                flags.append(f"{name}: uses {c} ({d['primary'][:40]}) but never "
                             f"says {' or '.join(want)}")
        lines.append("")

    lines.append("## Wrongly labelled codes")
    lines.append("")
    lines.extend(f"- {p}" for p in pair_flags) if pair_flags else lines.append(
        "None. No code is followed by another code's disease word.")
    lines.append("")
    lines.append("## Flags")
    lines.append("")
    if flags:
        for f in flags:
            lines.append(f"- {f}")
    else:
        lines.append("None. Every code used in a document has a matching disease word.")
    lines.append("")
    lines.append("A flag is a prompt to read the sentence, not proof of an error;")
    lines.append("a clean run is not proof of correctness either.")

    path = os.path.join(OUT, "label_audit.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {path}")
    if strict and (flags or pair_flags):
        print(f"\nFAIL: {len(flags)} unnamed code(s), {len(pair_flags)} wrong "
              f"label(s). Read the sentence, then fix the text.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
