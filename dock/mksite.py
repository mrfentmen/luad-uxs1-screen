"""Build the GitHub Pages site from SUMMARY.md.

The site is not a second copy of the text: it is rendered from SUMMARY.md by the
same Markdown subset renderer the PDF uses, so there is one source and it cannot
drift.

Output goes to docs/, which GitHub Pages serves as the site root. The PDF is
copied in so the "read the paper" link works without leaving the site.

    python3 mksite.py
"""
import builtins
import contextlib
import io
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, HERE)

import mkhtml  # noqa: E402
from mkhtml import CSS, render  # noqa: E402

# The files the page is built from are recorded as they are opened, so the
# trigger list CI asks for (--inputs) cannot drift from what this script reads.
TRACE = set()


def _tracking_open(file, mode="r", *args, **kwargs):
    if not any(flag in mode for flag in "wax+"):
        try:
            path = os.path.abspath(os.fspath(file))
        except TypeError:
            path = ""
        if (path.startswith(ROOT + os.sep) and "__pycache__" not in path
                and not path.startswith(DOCS + os.sep)):
            TRACE.add(os.path.relpath(path, ROOT).replace(os.sep, "/"))
    return _real_open(file, mode, *args, **kwargs)


_real_open = builtins.open

# Copied into docs/ unchanged. Each output is explained by the file it came from.
COPIES = ("MANUSCRIPT.pdf", "AUDIT-2P.pdf", "SCREEN-FAILED.pdf",
          "email-nidetzky.txt", "arxiv/luad-uxs1-screen-source.zip")

# Each part of the page names the file it is made from in a comment, so the docs
# guard can ask for that one file when the part changes, not for any source.
PAGE_SOURCES = (
    ("toc", "SUMMARY.md"),
    ("which-pdf", "README.md"),
    ("body", "SUMMARY.md"),
    ("corrections", "CORRECTIONS.md"),
    ("retrospective", "RETROSPECTIVE.md"),
    ("footer", "CORRECTIONS.md"),
)

EXTRA_CSS = """
.banner { border-bottom: 0.5pt solid #ccc; padding-bottom: 10pt; margin-bottom: 18pt; }
.banner .kicker { font-family: ui-sans-serif, system-ui, sans-serif; font-size: 8.5pt;
                  letter-spacing: 0.12em; text-transform: uppercase; color: #777; }
.banner h1 { margin: 6pt 0 4pt 0; }
.links { font-family: ui-sans-serif, system-ui, sans-serif; font-size: 9pt;
         margin-top: 8pt; }
.links a { color: #2f4f6f; text-decoration: none; border-bottom: 0.5pt solid #9bb0c4;
           margin-right: 14pt; }
.links a:hover { border-bottom-color: #2f4f6f; }
.footer { margin-top: 28pt; padding-top: 10pt; border-top: 0.5pt solid #ccc;
          font-family: ui-sans-serif, system-ui, sans-serif; font-size: 8pt;
          color: #777; }
.footer .stamp { margin-bottom: 5pt; color: #444; }
#corrections, #retrospective, #which-pdf { margin-top: 26pt;
  padding-top: 12pt; border-top: 0.5pt solid #ccc; }
#corrections h2, #retrospective h2, #which-pdf h2 { font-size: 13pt; }
#which-pdf table { font-size: 8.6pt; }
.toc { font-family: ui-sans-serif, system-ui, sans-serif; font-size: 8.6pt;
       margin: 0 0 20pt 0; padding: 9pt 12pt; background: #f7f7f5;
       border-left: 2.5pt solid #2f4f6f; }
.toc b { display: block; margin-bottom: 3pt; letter-spacing: 0.04em;
         text-transform: uppercase; font-size: 7.6pt; color: #555; }
.toc ul { margin: 0; padding-left: 14pt; }
.toc li { margin: 1.5pt 0; }
@media (max-width: 620px) {
  body { font-size: 10.5pt; }
  .banner h1 { font-size: 15pt; }
}
"""


def _inputs():
    # The modules do the rendering but are imported, not opened; name them.
    here = {os.path.relpath(__file__, ROOT),
            os.path.relpath(mkhtml.__file__, ROOT)}
    srcs = sorted(TRACE | here)
    bad = [s for s in srcs
           if s.startswith(("docs/", "out/")) or "__pycache__" in s]
    if bad:
        raise SystemExit(f"recorded input is generated output: {bad}")
    return srcs


def _pairs():
    """Which source makes each file in docs/, part by part for the page."""
    _inputs()  # raises if a generated path was recorded as a source
    pairs = {f"docs/{os.path.basename(name)}": [name] for name in COPIES
             if os.path.exists(os.path.join(ROOT, name))}
    pairs["docs/index.html"] = {
        "head": ["dock/mksite.py"],
        **{part: [src] for part, src in PAGE_SOURCES},
    }
    pairs["docs/.nojekyll"] = ["dock/mksite.py"]
    return pairs


def main():
    quiet = "--inputs" in sys.argv or "--pairs" in sys.argv
    builtins.open = _tracking_open
    try:
        with contextlib.redirect_stdout(io.StringIO()) if quiet else contextlib.nullcontext():
            _build(dry=quiet)
    finally:
        builtins.open = _real_open
    if "--inputs" in sys.argv:
        print("|".join(_inputs()))
    elif "--pairs" in sys.argv:
        print(json.dumps(_pairs()))


def _build(dry=False):
    md_path = os.path.join(ROOT, "SUMMARY.md")
    with open(md_path, encoding="utf-8") as fh:
        md = fh.read()

    body = render(md)
    # Drop the summary's own H1; the banner carries the title.
    if body.startswith("<h1>"):
        body = body[body.index("</h1>") + 5:]

    # The corrections log is part of the page, not a link away. A site that shows
    # only what survived is a brochure; the log is the reason to trust the rest.
    corr = ""
    last = ""
    corr_path = os.path.join(ROOT, "CORRECTIONS.md")
    if os.path.exists(corr_path):
        with open(corr_path, encoding="utf-8") as fh:
            cm = fh.read()
        m = re.search(r"Last change:\s*(\d{4}-\d{2}-\d{2})", cm)
        last = m.group(1) if m else ""
        cbody = render(cm)
        if cbody.startswith("<h1>"):
            cbody = cbody[cbody.index("</h1>") + 5:]
        corr = f'<section id="corrections">{cbody}</section>'

    # The reading order lives in README.md, which is the single source. Pull the
    # section out rather than keeping a second copy that can drift.
    which = ""
    readme_path = os.path.join(ROOT, "README.md")
    if os.path.exists(readme_path):
        with open(readme_path, encoding="utf-8") as fh:
            readme = fh.read()
        m = re.search(r"^## Which PDF\s*\n(.*?)(?=^## |\Z)", readme,
                      re.M | re.S)
        if m:
            which = (f'<section id="which-pdf">{render(m.group(1))}'
                     f"</section>")
        else:
            # Renaming the heading in README.md would silently drop the section
            # from the site. Fail instead of publishing a page missing it.
            raise SystemExit("README.md has no '## Which PDF' section; the site "
                             "would lose it. Restore the heading.")

    retro = ""
    retro_path = os.path.join(ROOT, "RETROSPECTIVE.md")
    if os.path.exists(retro_path):
        with open(retro_path, encoding="utf-8") as fh:
            rbody = render(fh.read())
        if rbody.startswith("<h1>"):
            rbody = rbody[rbody.index("</h1>") + 5:]
        retro = f'<section id="retrospective">{rbody}</section>'

    # Give every body heading an id and a table of contents. The page is long and
    # the anchors are also what the nav links promise.
    seen = {}

    def add_id(mm):
        text = re.sub(r"<[^>]+>", "", mm.group(1)).strip()
        slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        return (f'<h2 id="{slug if not n else slug + "-" + str(n)}">'
                f"{mm.group(1)}</h2>")

    body = re.sub(r"<h2>(.*?)</h2>", add_id, body, flags=re.S)
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body, flags=re.S)
    # The contents lists the page in reading order: the reading-order block, the
    # summary's own headings, then the two appended sections.
    entries = [("which-pdf", "Which PDF")]
    for i, t in heads:
        label = re.sub(r"<[^>]+>", "", t).strip()
        if len(label) > 58:
            label = label[:57].rsplit(" ", 1)[0] + "\u2026"
        entries.append((i, label))
    if corr:
        entries.append(("corrections", "Corrections"))
    if retro:
        entries.append(("retrospective", "Retrospective"))
    dedup, seen_ids = [], set()
    for i, t in entries:
        if i in seen_ids:
            continue
        seen_ids.add(i)
        dedup.append((i, t))
    entries = dedup
    toc = ""
    if len(entries) >= 2:
        items = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in entries)
        toc = f'<nav class="toc"><b>On this page</b><ul>{items}</ul></nav>'

    if not dry:
        os.makedirs(DOCS, exist_ok=True)
    for name in COPIES:
        src = os.path.join(ROOT, name)
        if not os.path.exists(src):
            continue
        if dry:
            # Record the read without writing a copy.
            with open(src, "rb"):
                pass
        else:
            shutil.copy2(src, os.path.join(DOCS, os.path.basename(name)))

    head = f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A virtual screen of UXS1 in lung adenocarcinoma</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='6' fill='%232f4f6f'/><text x='16' y='23' font-size='19' font-family='system-ui' fill='white' text-anchor='middle'>U</text></svg>">
<meta name="description" content="A computational check of two published claims about
UXS1 in lung adenocarcinoma: one holds in a patient subset, one does not.">
<style>{CSS}{EXTRA_CSS}
body {{ max-width: 720px; margin: 0 auto; padding: 28px 20px 60px; }}
</style></head>
<body>
<div class="banner">
  <div class="kicker">Computation only &middot; no wet lab</div>
  <h1>A virtual screen that measured its own failure</h1>
  <div class="links">
    <a href="MANUSCRIPT.pdf">Read the paper (PDF, 13 pages)</a>
    <a href="AUDIT-2P.pdf">Two-page audit of the inhibitor claim</a>
    <a href="email-nidetzky.txt">The email that asks for the assay</a>
    <a href="https://github.com/mrfentmen/luad-uxs1-screen">Code and data</a>
    <a href="https://github.com/mrfentmen/luad-uxs1-screen/blob/main/RESULTS.md">Results log</a>
    <a href="SCREEN-FAILED.pdf">Why the screen failed</a>
    <a href="luad-uxs1-screen-source.zip">arXiv source</a>
    <a href="#which-pdf">Which PDF</a>
    <a href="#retrospective">Retrospective</a>
    <a href="#corrections">Corrections</a>
  </div>
</div>
"""
    footer = f"""<div class="footer">
  <div class="stamp">Last change: {last or "see corrections"} &middot;
    every error found after publication is listed above, not removed.</div>
  The full manuscript, the docking log and every retraction are in the
  repository. Derived public data keeps its sources&rsquo; terms; see LICENSE.
</div>
</body></html>
"""
    sections = {"toc": toc, "which-pdf": which, "body": body,
                "corrections": corr, "retrospective": retro, "footer": footer}
    page = head + "".join(
        f"<!-- part: {part} from {src} -->\n{sections[part]}\n"
        for part, src in PAGE_SOURCES)
    out = os.path.join(DOCS, "index.html")
    if 'id="which-pdf"' not in page:
        raise SystemExit("the generated page lost the which-pdf section")
    if dry:
        return
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)

    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    print(f"wrote {out}  ({os.path.getsize(out) / 1024:.1f} KB)")
    print(f"  sections: {len(heads)}  tables: {body.count('<table>')}")


if __name__ == "__main__":
    main()
