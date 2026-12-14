#!/usr/bin/env python3
"""Decide whether a push can have changed the page, so the site job can skip.

A browser install costs more than the rest of the job. A push that touches only an
analysis script cannot move an anchor, so the browser steps are skipped and the
run summary says so.

    python3 code/site_trigger.py <base-rev>    # prints true or false
    python3 code/site_trigger.py --selftest
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
EXTRA = ("docs/", "code/anchor_test.js", ".github/workflows/checks.yml")


def inputs():
    """The page sources, from the builder itself."""
    out = subprocess.run([sys.executable, "dock/mksite.py", "--inputs"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return [p for p in out.stdout.strip().split("|") if p]


def pattern(sources):
    return "^(" + "|".join(re.escape(p) for p in list(sources) + list(EXTRA)) + ")"


def decides(names, sources):
    pat = re.compile(pattern(sources))
    return any(pat.match(name) for name in names)


def selftest():
    sources = ["SUMMARY.md", "dock/mkhtml.py", "arxiv/luad-uxs1-screen-source.zip"]
    cases = [
        (["code/ci_assert.py"], False),
        (["code/checks_doc.py", "RESULTS.md"], False),
        ([], False),
        (["SUMMARY.md"], True),
        (["dock/mkhtml.py"], True),
        (["arxiv/luad-uxs1-screen-source.zip"], True),
        (["docs/index.html"], True),
        (["code/anchor_test.js"], True),
        ([".github/workflows/checks.yml"], True),
    ]
    for names, want in cases:
        got = decides(names, sources)
        assert got == want, f"{names}: got {got}, want {want}"
    # A name that looks like a regex is matched literally, not as a pattern.
    assert not decides(["docsXindex.html"], sources)
    print(f"selftest ok ({len(cases) + 1} cases)")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    base = sys.argv[1] if len(sys.argv) > 1 else ""
    if not base or set(base) == {"0"}:
        print("true")
        return
    out = subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                         cwd=ROOT, capture_output=True, text=True)
    if out.returncode:
        # Cannot compare: run the browser test rather than skip it.
        print("true")
        return
    names = [line for line in out.stdout.splitlines() if line]
    print("\n".join(names), file=sys.stderr)
    print("true" if decides(names, inputs()) else "false")


if __name__ == "__main__":
    main()
