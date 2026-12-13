#!/usr/bin/env python3
"""Convert MANUSCRIPT.md into LaTeX arXiv can build, one file per section.

arXiv rejects PDF-only uploads in most categories, and the manuscript is Markdown
rendered by Chrome. This converts the Markdown subset the manuscript uses into
`article` LaTeX and writes a file per `##` heading under `arxiv/sections/`, so a
reviewer can edit one section without scrolling through 370 lines and a diff shows
which section changed.

Not a general Markdown converter. Anything unrecognised becomes a paragraph, so a
mistake appears in the PDF rather than disappearing.

    python3 mktex.py
    tools/tectonic -X compile arxiv/luad-uxs1-screen.tex
"""
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "MANUSCRIPT.md")
OUTDIR = os.path.join(ROOT, "arxiv")
SECTIONS = os.path.join(OUTDIR, "sections")
TEX = os.path.join(OUTDIR, "luad-uxs1-screen.tex")
FIGSRC = os.path.join(ROOT, "figures")
FIGDST = os.path.join(OUTDIR, "figures")

SPECIALS = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}
UNICODE = {
    "\u2264": r"$\le$", "\u2265": r"$\ge$", "\u00d7": r"$\times$",
    "\u2212": r"$-$", "\u00b5": r"$\mu$", "\u00c5": r"\AA{}",
    "\u00b0": r"\textdegree{}", "\u2192": r"$\rightarrow$",
    "\u00b2": r"$^2$", "\u2013": "--", "\u2014": "---",
    "\u201c": "``", "\u201d": "''", "\u2018": "`", "\u2019": "'",
    "\u2026": r"\ldots{}", "\u00b1": r"$\pm$", "\u03c7": r"$\chi$",
    "\u0394": r"$\Delta$", "\u2248": r"$\approx$", "\u00a0": "~",
}


def esc(text):
    out = []
    for ch in text:
        out.append(SPECIALS.get(ch, ch))
    text = "".join(out)
    for k, v in UNICODE.items():
        text = text.replace(k, v)
    return text


def inline(text):
    s = esc(text)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\\emph{\1}", s)
    s = re.sub(r"`(.+?)`", r"\\texttt{\1}", s)
    return s


def strip_number(heading):
    return re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", heading).strip()


def slugify(heading):
    s = re.sub(r"[^a-z0-9]+", "-", strip_number(heading).lower()).strip("-")
    return (s[:28].rstrip("-") or "section")


def parse_table(lines):
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]
    sep = rows[1]
    head, body = rows[0], rows[2:]
    if len(head) == 2:
        spec = r"p{0.44\linewidth}p{0.46\linewidth}"
        size = r"\footnotesize"
    else:
        spec = "".join("r" if c.endswith(":") else "l" for c in sep)
        size = r"\small" if len(head) < 5 else r"\footnotesize"
    out = [r"\begin{center}" + size, r"\begin{tabular}{" + spec + "}", r"\hline",
           " & ".join(inline(c) for c in head) + r" \\", r"\hline"]
    for r in body:
        r = (r + [""] * len(head))[:len(head)]
        out.append(" & ".join(inline(c) for c in r) + r" \\")
    out += [r"\hline", r"\end{tabular}", r"\end{center}"]
    return "\n".join(out)


def author():
    path = os.path.join(ROOT, "AUTHORS.md")
    name = aff = "TODO"
    if os.path.exists(path):
        txt = open(path, encoding="utf-8").read()
        m = re.search(r"^\s*Name:\s*(.+)$", txt, re.M)
        if m:
            name = m.group(1).strip()
        m = re.search(r"^\s*Affiliation:\s*(.+)$", txt, re.M)
        if m:
            aff = m.group(1).strip()
    if "TODO" in name:
        return r"Author to be supplied --- see AUTHORS.md"
    return f"{inline(name)} \\\\ {inline(aff)}" if "TODO" not in aff else inline(name)


def convert(md):
    """Return (title, [(filename, [latex lines])])."""
    lines = md.splitlines()
    title = "Manuscript"
    sections = [{"slug": "00-frontmatter", "lines": []}]
    i = 0
    while i < len(lines):
        s = lines[i].rstrip()
        st = s.strip()
        out = sections[-1]["lines"]

        if not st:
            i += 1
            continue

        if st.startswith("# ") and title == "Manuscript":
            title = st[2:].strip()
            i += 1
            continue

        if st.startswith("## "):
            name = strip_number(st[3:])
            sections.append({"slug": slugify(st[3:]), "lines": [], "name": name})
            i += 1
            continue

        if st.startswith("### "):
            out.append(r"\subsection{" + inline(strip_number(st[4:])) + "}")
            i += 1
            continue

        if st.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            out.append(parse_table(block))
            continue

        m_img = re.match(r"!\[(.*?)\]\((.+?)\)$", st)
        if m_img:
            out.append(r"\begin{figure}[H]\centering")
            out.append(r"\includegraphics[width=0.92\linewidth]{" + m_img.group(2) + "}")
            out.append(r"\end{figure}")
            i += 1
            continue

        if st == "---":
            i += 1
            continue

        m_ul = re.match(r"^[-*]\s+", st)
        m_ol = re.match(r"^\d+\.\s+", st)
        if m_ul or m_ol:
            ordered = bool(m_ol)
            env = "enumerate" if ordered else "itemize"
            items = []
            while i < len(lines):
                cur = lines[i]
                if not cur.strip():
                    break
                pattern = r"^\d+\.\s+(.*)" if ordered else r"^[-*]\s+(.*)"
                m2 = re.match(pattern, cur.strip())
                if m2:
                    items.append(m2.group(1))
                    i += 1
                elif items and cur[:1] in (" ", "\t"):
                    items[-1] += " " + cur.strip()
                    i += 1
                else:
                    break
            out.append(r"\begin{" + env + "}")
            out += [r"\item " + inline(x) for x in items]
            out.append(r"\end{" + env + "}")
            continue

        if st.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(r"\begin{quote}" + inline(" ".join(buf)) + r"\end{quote}")
            continue

        buf = [st]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("|", "#", ">", "!["))
                    or nxt == "---" or re.match(r"^[-*]\s+", nxt)
                    or re.match(r"^\d+\.\s+", nxt)):
                break
            buf.append(nxt)
            i += 1
        text = " ".join(buf)
        out.append(r"{\small " + inline(text) + "}" if text.startswith("**Figure")
                   else inline(text))

    files = []
    for idx, sec in enumerate(sections):
        body = sec["lines"]
        if idx == 0:
            # The opening note lives in the front matter, before any section.
            pass
        else:
            name = sec.get("name", "")
            head = (r"\section*{Abstract}" if name.lower() == "abstract"
                    else r"\section{" + inline(name) + "}")
            body = [head] + body
        slug = sec["slug"] if idx else "00-frontmatter"
        files.append((f"{idx:02d}-{slug}" if idx else "00-frontmatter", body))
    return title, files


def main():
    md = open(SRC, encoding="utf-8").read()
    title, files = convert(md)
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(SECTIONS, exist_ok=True)

    for f in os.listdir(SECTIONS):
        if f.endswith(".tex"):
            os.remove(os.path.join(SECTIONS, f))

    if os.path.isdir(FIGSRC):
        os.makedirs(FIGDST, exist_ok=True)
        for f in sorted(os.listdir(FIGSRC)):
            if f.lower().endswith((".png", ".jpg", ".pdf")):
                shutil.copy2(os.path.join(FIGSRC, f), os.path.join(FIGDST, f))

    inputs = []
    for name, body in files:
        path = os.path.join(SECTIONS, name + ".tex")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n\n".join(body) + "\n")
        inputs.append(name)

    preamble = r"""\documentclass[11pt]{article}
\usepackage[a4paper,margin=24mm]{geometry}
\usepackage{graphicx}
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{float}
\usepackage{microtype}
\usepackage{xurl}
\usepackage[hidelinks]{hyperref}
\usepackage{url}
\sloppy
\title{""" + inline(title) + r"""}
\author{""" + author() + r"""}
\date{December 2026}
\begin{document}
\maketitle
"""
    tex = preamble + "\n".join(r"\input{sections/" + n + "}" for n in inputs) \
        + "\n\n\\end{document}\n"
    with open(TEX, "w", encoding="utf-8") as fh:
        fh.write(tex)

    total = sum(open(os.path.join(SECTIONS, n + ".tex"), encoding="utf-8").read().count("\\section")
                for n in inputs)
    print(f"wrote {TEX}")
    print(f"  section files {len(inputs)}  sections {total}  "
          f"tables {sum(open(os.path.join(SECTIONS, n + '.tex'), encoding='utf-8').read().count(chr(92) + 'begin{tabular}') for n in inputs)}  "
          f"figures {sum(open(os.path.join(SECTIONS, n + '.tex'), encoding='utf-8').read().count(chr(92) + 'begin{figure}') for n in inputs)}")


if __name__ == "__main__":
    main()
