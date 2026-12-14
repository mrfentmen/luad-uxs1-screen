"""Fail when a file in docs/ is not explained by its own source.

The site is generated from a handful of files. If a docs/ file changes without the
file that produced it changing, either the page was hand-edited (it must not be),
or an output was built from something the map does not name. Both are worth
stopping for.

index.html is checked part by part: every part carries a comment naming the file
it is made from, so editing the corrections block by hand fails even when
SUMMARY.md changed in the same commit. The markers must also appear once each and
in the builder's order: a dropped, repeated or reordered section fails.

    python3 code/site_guard.py <base-rev>     # CI
    python3 code/site_guard.py --selftest     # check the rule itself
    python3 code/site_guard.py --map          # docs -> source table
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
INDEX = "docs/index.html"
MARK = re.compile(r"<!-- part: (\S+) from (\S+) -->")


def page_pairs():
    """docs/ file -> the sources that produce it, from the builder itself."""
    out = subprocess.run([sys.executable, "dock/mksite.py", "--pairs"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def changed(base):
    out = subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if line]


def parts(html):
    """part name -> (source file, html slice), from the builder's comments."""
    pieces = MARK.split(html)
    found = {"head": ("dock/mksite.py", pieces[0])}
    for i in range(1, len(pieces) - 2, 3):
        found[pieces[i]] = (pieces[i + 1], pieces[i + 2])
    return found


def fragment_bad(old, new, names):
    """Parts of the page that differ while their own source did not change."""
    bad = []
    for name in sorted(set(old) | set(new)):
        src = (new.get(name) or old.get(name))[0]
        if src in names or "dock/mksite.py" in names:
            continue
        if name in old and name in new and old[name][1] == new[name][1]:
            continue
        bad.append((f"{INDEX}#{name}", [src]))
    return bad


def index_bad(base, names):
    """The page compared part by part against the same page at the base commit."""
    path = os.path.join(ROOT, INDEX)
    if not os.path.exists(path):
        return [(INDEX, ["dock/mksite.py"])]
    show = subprocess.run(["git", "show", f"{base}:{INDEX}"], cwd=ROOT,
                          capture_output=True, text=True)
    new = parts(open(path, encoding="utf-8").read())
    if show.returncode:
        # New page: there is no old part to compare, so ask for any source.
        srcs = sorted({src for src, _ in new.values()})
        return [] if any(src in names for src in srcs) else [(INDEX, srcs)]
    return fragment_bad(parts(show.stdout), new, names)


def missing_sources(html, base=ROOT):
    """Part markers that name a file the repository does not have."""
    return sorted({src for src, _ in parts(html).values()
                   if not os.path.exists(os.path.join(base, src))})


def markers(html):
    """The part markers in page order, as (part, source)."""
    return [(m.group(1), m.group(2)) for m in MARK.finditer(html)]


def marker_problems(html, expected):
    """Markers that are missing, repeated, unknown or out of the build's order."""
    names = [name for name, _ in markers(html)]
    bad = []
    for name in expected:
        if name not in names:
            bad.append(f"missing part: {name}")
    for name in sorted(set(names)):
        if names.count(name) > 1:
            bad.append(f"duplicate part: {name}")
        if name not in expected:
            bad.append(f"unknown part: {name}")
    order = [name for name in names if name in expected]
    want = [name for name in expected if name in names]
    if len(order) == len(set(order)) and order != want:
        bad.append(f"parts out of order: {order} instead of {want}")
    return bad


def unexplained(names, pairs):
    """Every changed docs/ file whose own source did not change."""
    bad = []
    for name in names:
        if not name.startswith("docs/") or name == INDEX:
            continue
        want = pairs.get(name)
        if want is None or not any(src in names for src in want):
            bad.append((name, want or []))
    return bad


def table(pairs):
    rows = ["| published file | made from |", "| --- | --- |"]
    for name in sorted(pairs):
        want = pairs[name]
        if isinstance(want, dict):
            for part in sorted(want):
                rows.append(f"| `{name}` &middot; {part} | `{want[part][0]}` |")
        else:
            rows.append(f"| `{name}` | `{', '.join(want)}` |")
    return "\n".join(rows)


def selftest():
    sample = ("<p>head</p>\n"
              "<!-- part: body from SUMMARY.md --><p>one</p>\n"
              "<!-- part: corrections from CORRECTIONS.md --><p>two</p>\n")
    old = parts(sample)
    body = parts("<p>head</p>\n"
                 "<!-- part: body from SUMMARY.md --><p>ONE</p>\n"
                 "<!-- part: corrections from CORRECTIONS.md --><p>two</p>\n")
    corr = parts("<p>head</p>\n"
                 "<!-- part: body from SUMMARY.md --><p>one</p>\n"
                 "<!-- part: corrections from CORRECTIONS.md --><p>TWO</p>\n")
    cases = [
        (old, old, ["SUMMARY.md"], 0),
        (old, body, ["SUMMARY.md"], 0),
        (old, body, ["CORRECTIONS.md"], 1),   # the hole the flat rule had
        (old, corr, ["CORRECTIONS.md"], 0),
        (old, corr, ["SUMMARY.md"], 1),
        (old, corr, ["dock/mksite.py"], 0),   # the builder explains every part
    ]
    for a, b, names, want in cases:
        got = len(fragment_bad(a, b, names))
        assert got == want, f"{names}: got {got} unexplained, want {want}"

    pairs = {"docs/MANUSCRIPT.pdf": ["MANUSCRIPT.pdf"],
             "docs/.nojekyll": ["dock/mksite.py"]}
    flat = [
        (["docs/MANUSCRIPT.pdf", "MANUSCRIPT.pdf"], 0),
        (["docs/MANUSCRIPT.pdf", "SUMMARY.md"], 1),   # wrong pair
        (["docs/extra.txt", "SUMMARY.md"], 1),        # unknown output
        (["code/checks_doc.py"], 0),
    ]
    for names, want in flat:
        got = len(unexplained(names, pairs))
        assert got == want, f"{names}: got {got} unexplained, want {want}"

    # Every part marker must name a file that exists on disk.
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "SUMMARY.md"), "w").close()
        assert missing_sources(sample, tmp) == ["CORRECTIONS.md", "dock/mksite.py"]

    # The markers must be complete, unique and in the builder's order.
    expected = ["body", "corrections"]
    dropped = sample.replace(
        "<!-- part: corrections from CORRECTIONS.md --><p>two</p>\n", "")
    swapped = ("<p>head</p>\n"
               "<!-- part: corrections from CORRECTIONS.md --><p>two</p>\n"
               "<!-- part: body from SUMMARY.md --><p>one</p>\n")
    repeated = sample + "<!-- part: body from SUMMARY.md --><p>x</p>\n"
    unknown = sample + "<!-- part: extra from SUMMARY.md --><p>x</p>\n"
    marks = [
        (sample, expected, 0),
        (sample, ["body"], 1),            # corrections missing from the build
        (dropped, expected, 1),           # dropped by hand
        (swapped, expected, 1),           # order the builder never writes
        (repeated, expected, 1),          # a part printed twice
        (unknown, expected, 1),           # a part the builder does not make
        (unknown, expected + ["extra"], 0),
    ]
    for html, want_parts, want in marks:
        got = len(marker_problems(html, want_parts))
        assert got == want, f"{want_parts}: got {got} problems, want {want}"
    print(f"selftest ok ({len(cases) + len(flat) + 1 + len(marks)} cases)")


def main():
    if "--map" in sys.argv:
        print(table(page_pairs()))
        return
    if "--selftest" in sys.argv:
        selftest()
        return
    pairs = page_pairs()
    index = os.path.join(ROOT, INDEX)
    if os.path.exists(index):
        with open(index, encoding="utf-8") as fh:
            html = fh.read()
        missing = missing_sources(html)
        if missing:
            print(f"::error::{INDEX} names sources that do not exist:"
                  f" {', '.join(missing)}")
            sys.exit(1)
        # The page head is written before the first marker, so no marker names
        # it; every other part must carry exactly one.
        expected = [part for part in pairs[INDEX] if part != "head"]
        bad_marks = marker_problems(html, expected)
        if bad_marks:
            print(f"::error::{INDEX} part markers do not match the build:")
            for problem in bad_marks:
                print(f"  - {problem}")
            print("Run 'python3 dock/mksite.py' and commit the result.")
            sys.exit(1)
    base = sys.argv[1] if len(sys.argv) > 1 else ""
    if not base or set(base) == {"0"}:
        print("no base revision; nothing to compare")
        return
    names = changed(base)
    if not any(name.startswith("docs/") for name in names):
        print("docs/ unchanged")
        return
    bad = unexplained(names, pairs)
    if INDEX in names:
        bad += index_bad(base, names)
    if not bad:
        print("every docs/ change is explained by its own source")
        return
    for name, want in bad:
        print(f"::error::{name} changed, but none of its sources changed:"
              f" {', '.join(want) if want else 'this output has no source'}")
    print("Do not hand-edit docs/: change the source and rerun dock/mksite.py.")
    sys.exit(1)


if __name__ == "__main__":
    main()
