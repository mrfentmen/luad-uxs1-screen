"""Fail when docs/ is not exactly what its sources build now.

site_guard.py asks whether each published file has a changed source. This asks the
stronger question: is the published page the page those sources make? A page
rebuilt from only some of them passes the first test and fails this one.

    python3 code/stale_check.py
    python3 code/stale_check.py --selftest
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import site_guard  # noqa: E402

def build(dest):
    """Build the site from a copy of its inputs, leaving docs/ untouched."""
    out = subprocess.run([sys.executable, "dock/mksite.py", "--inputs"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    for rel in out.stdout.strip().split("|"):
        target = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), target)
    subprocess.run([sys.executable, "dock/mksite.py"], cwd=dest, check=True,
                   capture_output=True)
    return os.path.join(dest, "docs")


def files(directory):
    found = {}
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, directory).replace(os.sep, "/")
            with open(full, "rb") as fh:
                found[rel] = fh.read()
    return found


def compare(built, published):
    """Output files that differ, are missing, or were added by hand."""
    a, b = files(built), files(published)
    return sorted(name for name in set(a) | set(b) if a.get(name) != b.get(name))


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "repo")
        built = build(repo)
        published = os.path.join(ROOT, "docs")
        assert not compare(built, published), "the committed docs/ is already stale"

        # Both sources change, but the page is rebuilt from one of them only: the
        # corrections block still comes from the old build.
        for name in ("SUMMARY.md", "CORRECTIONS.md"):
            with open(os.path.join(repo, name), "a", encoding="utf-8") as fh:
                fh.write("\nA sentence the build must carry.\n")
        subprocess.run([sys.executable, "dock/mksite.py"], cwd=repo, check=True,
                       capture_output=True)
        page = os.path.join(repo, "docs", "index.html")
        html = open(page, encoding="utf-8").read()
        old = site_guard.parts(open(os.path.join(published, "index.html"),
                                    encoding="utf-8").read())
        html = html.replace(site_guard.parts(html)["corrections"][1],
                            old["corrections"][1])
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(html)

        diff = compare(os.path.join(repo, "docs"), published)
        assert diff == ["index.html"], f"partial rebuild not caught: {diff}"
        # The pair guard, which only asks whether a source changed, passes it.
        flat = site_guard.unexplained(["docs/index.html", "SUMMARY.md"],
                                      {"docs/index.html": ["SUMMARY.md"]})
        assert not flat, "the pair guard was expected to miss this case"
    print("selftest ok (partial rebuild caught, pair guard missed it)")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    with tempfile.TemporaryDirectory() as tmp:
        built = build(os.path.join(tmp, "repo"))
        diff = compare(built, os.path.join(ROOT, "docs"))
    if not diff:
        print("docs/ is exactly what its sources build")
        return
    for name in diff:
        print(f"::error::docs/{name} is not what the sources build now")
    print("Run 'python3 dock/mksite.py' and commit the result.")
    sys.exit(1)


if __name__ == "__main__":
    main()
