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

    # The step names matter too: the guide tells a reader which step is supposed
    # to protect what. A renamed step would leave the guide pointing at nothing.
    jobs_text = wf.split("\njobs:\n", 1)[-1]
    jobs = re.findall(r"^  ([a-z][\w-]*):\s*$", jobs_text, re.M)
    steps = []
    for block in re.findall(r"^\s{6}- name: (.+?)\n(.*?)(?=^\s{6}- |\Z)",
                            jobs_text, re.M | re.S):
        name, body = block
        if "run:" in body and re.search(r"(?:code|dock)/|node code", body):
            steps.append(name.strip())

    miss_jobs = [j for j in jobs if f"`{j}`" not in doc and f"{j} job" not in doc]
    miss_steps = [s for s in steps if s not in doc]

    print(f"workflow script references: {len(refs)}, missing from CHECKS.md: "
          f"{len(missing)}")
    print(f"jobs: {len(jobs)}, undocumented: {len(miss_jobs)}")
    print(f"steps that run a check: {len(steps)}, undocumented: {len(miss_steps)}")
    for m in missing:
        print(f"MISSING CHECKS.md script: {m}")
    for j in miss_jobs:
        print(f"MISSING CHECKS.md job: {j}")
    for s in miss_steps:
        print(f"MISSING CHECKS.md step: {s}")
    return 1 if (missing or miss_jobs or miss_steps) else 0


if __name__ == "__main__":
    sys.exit(main())
