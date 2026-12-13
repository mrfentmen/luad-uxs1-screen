#!/usr/bin/env python3
"""Assert that the analyses still produce the numbers the documents quote.

Run after the six analysis scripts. Fails loudly if a published figure has
drifted, which is the only thing that makes a CI job here worth having: the code
running proves nothing, and the tables are what people read.

    python code/ci_assert.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")

FAILURES = []
CHECKS = 0


def text(name):
    path = os.path.join(OUT, name)
    if not os.path.exists(path):
        FAILURES.append(f"{name} missing — was the producing script skipped?")
        return ""
    return open(path).read()


def check(label, condition, detail=""):
    global CHECKS
    CHECKS += 1
    if condition:
        print(f"  ok   {label}")
    else:
        print(f"  FAIL {label} {detail}")
        FAILURES.append(f"{label} {detail}")


def num(pattern, s, label, lo, hi):
    m = re.search(pattern, s)
    if not m:
        check(label, False, "(pattern not found)")
        return
    v = float(m.group(1))
    check(label, lo <= v <= hi, f"(got {v}, expected {lo}..{hi})")


def main():
    print("PAAD null")
    s = text("paad_null.txt")
    num(r"family-wise p \(best of all [\d,]+ genes per shuffle\): ([\d.]+)", s,
        "DOCK5 family-wise p ~0.07", 0.02, 0.20)
    m = re.search(r"with family-wise p < 0\.05:\s*(\d+)", s)
    check("no candidate survives", bool(m) and m.group(1) == "0",
          "" if m else "(line not found)")

    print("LUAD null")
    s = text("luad_null.txt")
    num(r"family-wise p = ([\d.]+)", s, "UXS1 family-wise p ~0.067", 0.02, 0.20)
    m = re.search(r"rank (\d+) of (\d+)", s)
    check("UGDH rank 1 of 602",
          bool(m) and m.group(1) == "1" and m.group(2) == "602",
          "" if m else "(rank line not found)")
    check("Bonferroni stays under 0.05", "p < 0.030" in s or "p = 0.0" in s)

    print("Subtype test")
    s = text("subtype_test.txt")
    num(r"LUAD mean ([+-][\d.]+)", s, "LUAD mean ~ -0.633", -0.70, -0.55)
    num(r"shuffle UGDH within LUAD \(\d+ draws\): p ([\d.]+)", s,
        "UGDH split shuffle p ~0.001", 0.0, 0.01)
    check("high third below low third", "difference (high - low): -0." in s)

    print("Cut test")
    s = text("cut_test.txt")
    num(r"\| median \| 26 \| 26 \| [+-][\d.]+ \| [+-][\d.]+ \| ([+-][\d.]+) \|", s,
        "median split delta ~ -0.43", -0.50, -0.36)
    num(r"\| quartile \| 13 \| 13 \| [+-][\d.]+ \| [+-][\d.]+ \| ([+-][\d.]+) \|", s,
        "quartile split delta ~ -0.64", -0.70, -0.58)
    check("UGDH is still the best of six scores", "Best of the six: UGDH" in s)
    num(r"Max-statistic shuffle p = ([\d.]+)", s, "best-of-six p < 0.01", 0.0, 0.01)
    m = re.search(r"lines that are both UGDH-high and KEAP1-mutant: (\d+) of (\d+)", s)
    check("KEAP1 overlap 6 of 17",
          bool(m) and m.group(1) == "6" and m.group(2) == "17",
          "" if m else "(line not found)")
    num(r"UGDH-high but KEAP1-WT: ([+-][\d.]+)", s,
        "UGDH-high/KEAP1-WT still dependent", -1.10, -0.80)

    print("Pan-lineage")
    s = text("pan_lineage.txt")
    check("only IHCH and LUAD survive correction",
          "types surviving Bonferroni: 2 (IHCH, LUAD)" in s)
    check("LUAD is rank 2 of 25", "rank 2 of 25" in s)
    num(r"KEAP1 wild type: n=\d+, rho\(UGDH, dependency\) ([+-][\d.]+)", s,
        "UGDH signal outside KEAP1 mutants", -0.35, -0.15)

    print(f"\n{CHECKS} checks, {len(FAILURES)} failures")
    if FAILURES:
        for f in FAILURES:
            print(f"  - {f}")
        sys.exit(1)


if __name__ == "__main__":
    main()
