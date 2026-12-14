"""CHECKS.md must name every script the workflow runs.

A guide that quietly stops mentioning a check is worse than no guide: it says the
check does not exist. This compares the two files token by token, no parsing.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows", "checks.yml")
DOC = os.path.join(ROOT, "CHECKS.md")


def main():
    with open(WF, encoding="utf-8") as fh:
        wf = fh.read()
    with open(DOC, encoding="utf-8") as fh:
        doc = fh.read()

    refs = sorted(set(re.findall(r"(?:python3?|node)\s+((?:code|dock)/[\w.-]+)", wf)))
    missing = [r for r in refs if os.path.basename(r) not in doc]

    print(f"workflow script references: {len(refs)}, missing from CHECKS.md: "
          f"{len(missing)}")
    for m in missing:
        print(f"MISSING CHECKS.md: {m}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
