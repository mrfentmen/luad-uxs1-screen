"""Fail when the built page changed but none of its sources did.

The site is generated from SUMMARY.md, the PDFs and a few other files. If docs/
changes without any of them changing, either the page was hand-edited (it must
not be), or mksite.py started reading a file that the recorded input list does
not name. Both are worth stopping for.

    python3 code/site_guard.py <base-rev>     # CI
    python3 code/site_guard.py --selftest     # check the rule itself
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))


def page_sources():
    """The builder's own record of what it read."""
    out = subprocess.run([sys.executable, "dock/mksite.py", "--inputs"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    srcs = set(out.stdout.strip().split("|"))
    # Not read by mksite.py, but the page test and the workflow belong to the page.
    srcs.add("code/anchor_test.js")
    srcs.add(".github/workflows/checks.yml")
    return srcs


def changed(base):
    out = subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if line]


def verdict(names, sources):
    """True when every docs/ change is explained by a source change."""
    page = any(name.startswith("docs/") for name in names)
    if not page:
        return True
    return any(name in sources for name in names)


def selftest():
    sources = {"SUMMARY.md", "MANUSCRIPT.pdf"}
    cases = [
        (["docs/index.html"], False),
        (["docs/index.html", "SUMMARY.md"], True),
        (["docs/MANUSCRIPT.pdf", "MANUSCRIPT.pdf"], True),
        (["code/checks_doc.py"], True),
        (["docs/index.html", "code/checks_doc.py"], False),
    ]
    for names, want in cases:
        got = verdict(names, sources)
        assert got is want, f"{names}: got {got}, want {want}"
    print(f"selftest ok ({len(cases)} cases)")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    base = sys.argv[1] if len(sys.argv) > 1 else ""
    if not base or set(base) == {"0"}:
        print("no base revision; nothing to compare")
        return
    names = changed(base)
    if not any(name.startswith("docs/") for name in names):
        print("docs/ unchanged")
        return
    if verdict(names, page_sources()):
        print("docs/ change is explained by a page source")
        return
    print("::error::docs/ changed but no page source did. Do not hand-edit docs/:"
          " change the source and rerun dock/mksite.py, or add the new input to"
          " what mksite.py records.")
    sys.exit(1)


if __name__ == "__main__":
    main()
