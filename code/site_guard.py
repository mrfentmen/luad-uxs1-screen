"""Fail when a file in docs/ is not explained by its own source.

The site is generated from SUMMARY.md, the PDFs and a few other files. If a docs/
file changes without the file that produced it changing, either the page was
hand-edited (it must not be), or an output was built from something the recorded
map does not name. Both are worth stopping for.

    python3 code/site_guard.py <base-rev>     # CI
    python3 code/site_guard.py --selftest     # check the rule itself
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))


def page_pairs():
    """docs/ file -> the sources that produce it, from the builder itself."""
    out = subprocess.run([sys.executable, "dock/mksite.py", "--pairs"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def changed(base):
    out = subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if line]


def unexplained(names, pairs):
    """Every changed docs/ file whose own source did not change."""
    bad = []
    for name in names:
        if not name.startswith("docs/"):
            continue
        want = pairs.get(name)
        if want is None or not any(src in names for src in want):
            bad.append((name, want or []))
    return bad


def selftest():
    pairs = {
        "docs/index.html": ["SUMMARY.md", "dock/mksite.py"],
        "docs/MANUSCRIPT.pdf": ["MANUSCRIPT.pdf"],
        "docs/.nojekyll": ["dock/mksite.py"],
    }
    cases = [
        (["docs/index.html"], 1),
        (["docs/index.html", "SUMMARY.md"], 0),
        (["docs/MANUSCRIPT.pdf", "MANUSCRIPT.pdf"], 0),
        (["docs/MANUSCRIPT.pdf", "SUMMARY.md"], 1),   # wrong pair
        (["docs/extra.txt", "SUMMARY.md"], 1),        # unknown output
        (["code/checks_doc.py"], 0),
    ]
    for names, want in cases:
        got = len(unexplained(names, pairs))
        assert got == want, f"{names}: got {got} unexplained, want {want}"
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
    bad = unexplained(names, page_pairs())
    if not bad:
        print("every docs/ change is explained by its own source")
        return
    for name, want in bad:
        print(f"::error::{name} changed, but none of its sources did:"
              f" {', '.join(want) if want else 'this output has no source'}")
    print("Do not hand-edit docs/: change the source and rerun dock/mksite.py.")
    sys.exit(1)


if __name__ == "__main__":
    main()
