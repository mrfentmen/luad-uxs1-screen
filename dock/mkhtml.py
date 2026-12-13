"""Render MANUSCRIPT.md to print-styled HTML for Chrome's PDF export.

There is no pandoc, no LaTeX and no python-docx on this machine, and adding one
would mean a package install for a job that needs a renderer for exactly one
document. So this handles the subset of Markdown the manuscript actually uses:
headings, paragraphs, bold/italic/code spans, pipe tables, blockquotes, bullet
and numbered lists, horizontal rules, and images.

Anything it does not recognise is passed through as a paragraph, so a malformed
table shows up as text on the page rather than vanishing.

    python3 mkhtml.py
"""
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "MANUSCRIPT.md")
DST = os.path.join(HERE, "..", "MANUSCRIPT.html")

CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; }
* { box-sizing: border-box; }
body { font-family: Georgia, "Times New Roman", serif; font-size: 10pt;
       line-height: 1.42; color: #111; max-width: 100%; margin: 0; }
h1 { font-size: 17pt; line-height: 1.2; margin: 0 0 10pt 0; font-weight: 700; }
h2 { font-size: 12.5pt; margin: 18pt 0 6pt 0; padding-bottom: 2pt;
     border-bottom: 0.6pt solid #bbb; page-break-after: avoid; }
h3 { font-size: 10.5pt; margin: 12pt 0 4pt 0; page-break-after: avoid; }
p { margin: 0 0 6pt 0; text-align: justify; }
p.cap { font-size: 8.4pt; color: #333; text-align: left; margin: 3pt 0 12pt 0; }
strong { font-weight: 700; }
code { font-family: Menlo, monospace; font-size: 8.3pt; background: #f4f4f4;
       padding: 0 1.5pt; border-radius: 2px; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt;
        margin: 4pt 0 10pt 0; page-break-inside: avoid; }
th { text-align: left; background: #f0f0f0; border-bottom: 0.8pt solid #888;
     font-weight: 600; }
th, td { padding: 2.6pt 5pt; border-bottom: 0.4pt solid #ddd;
         vertical-align: top; }
figure { margin: 8pt 0 10pt 0; page-break-inside: avoid; break-inside: avoid; }
figure img { width: 100%; border: 0.4pt solid #ddd; }
figcaption { font-size: 8.4pt; color: #333; margin-top: 3pt; }
blockquote { margin: 6pt 0; padding: 2pt 0 2pt 9pt; border-left: 2.5pt solid #bbb;
             color: #333; font-size: 9.4pt; }
ul, ol { margin: 0 0 6pt 0; padding-left: 16pt; }
li { margin: 0 0 2.5pt 0; }
hr { border: 0; border-top: 0.5pt solid #ccc; margin: 14pt 0; }
.title-note { font-size: 9pt; color: #555; margin-bottom: 14pt; }
"""


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def is_table_sep(line):
    s = line.strip()
    if not s.startswith("|"):
        return False
    body = s.replace("|", "").replace(":", "").replace("-", "").replace(" ", "")
    return body == ""


def cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def render(md):
    lines = md.split("\n")
    out = []
    i = 0
    first_h1 = True
    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        if s.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", s)
            if m:
                alt, src = m.group(1), m.group(2)
                img = (f'<img src="{html.escape(src)}" '
                       f'alt="{html.escape(alt)}">')
                # A caption paragraph directly after the image goes INSIDE the
                # <figure>. Left outside, Chrome is free to break the page
                # between them, and it did: Figure 3's caption landed on the
                # page after its image.
                j = i + 1
                while j < len(lines) and not lines[j].strip():
                    j += 1
                cap = None
                if j < len(lines) and lines[j].strip().startswith("**Figure"):
                    buf = []
                    while j < len(lines) and lines[j].strip():
                        buf.append(lines[j].strip())
                        j += 1
                    cap = " ".join(buf)
                    i = j
                else:
                    i += 1
                if cap:
                    out.append(f"<figure>{img}<figcaption>{inline(cap)}")
                    out[-1] += "</figcaption></figure>"
                else:
                    out.append(f"<figure>{img}</figure>")
                continue

        if s == "---":
            out.append("<hr>")
            i += 1
            continue

        if s.startswith("#"):
            m = re.match(r"(#+)\s+(.*)", s)
            lvl = len(m.group(1))
            txt = inline(m.group(2))
            if lvl == 1 and first_h1:
                out.append(f"<h1>{txt}</h1>")
                first_h1 = False
            else:
                out.append(f"<h{lvl}>{txt}</h{lvl}>")
            i += 1
            continue

        if s.startswith("|") and i + 1 < len(lines) and is_table_sep(lines[i + 1]):
            head = cells(lines[i])
            i += 2
            body = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                body.append(cells(lines[i]))
                i += 1
            width = len(head)
            for r in body:
                if len(r) != width:
                    print(f"  warning: table row has {len(r)} cells, header has "
                          f"{width}: {' | '.join(r)[:70]}", file=sys.stderr)
            t = ["<table><thead><tr>"]
            t += [f"<th>{inline(c)}</th>" for c in head]
            t.append("</tr></thead><tbody>")
            for r in body:
                r = (r + [""] * width)[:width]
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r)
                         + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
            continue

        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote>" + inline(" ".join(buf)) + "</blockquote>")
            continue

        m_ul = re.match(r"^[-*]\s+", s)
        m_ol = re.match(r"^(\d+)\.\s+", s)
        if m_ul or m_ol:
            ordered = bool(m_ol)
            items = []
            while i < len(lines):
                cur = lines[i]
                st = cur.strip()
                m2 = (re.match(r"^\d+\.\s+(.*)", st) if ordered
                      else re.match(r"^[-*]\s+(.*)", st))
                if m2:
                    items.append(m2.group(1))
                    i += 1
                    continue
                if not st:
                    break
                # An indented line is a wrapped continuation of the item above.
                # Without this the item splits, the list closes, and the next
                # list restarts at 1 — which is what happened to five of them.
                if items and cur[:1] in (" ", "\t"):
                    items[-1] += " " + st
                    i += 1
                    continue
                break
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>"
                       + "".join(f"<li>{inline(b)}</li>" for b in items)
                       + f"</{tag}>")
            continue

        # paragraph: consume until blank line or a block starter
        buf = [s]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or nxt.startswith(("|", "#", ">", "![", "---"))
                    or re.match(r"^[-*]\s+", nxt) or re.match(r"^\d+\.\s+", nxt)):
                break
            buf.append(nxt)
            i += 1
        text = " ".join(buf)
        cls = ' class="cap"' if text.startswith("**Figure") else ""
        out.append(f"<p{cls}>{inline(text)}</p>")

    return "\n".join(out)


def main():
    with open(SRC, encoding="utf-8") as fh:
        md = fh.read()
    body = render(md)
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>A virtual screen that measured its own failure</title>
<style>{CSS}</style></head>
<body>
{body}
</body></html>
"""
    with open(DST, "w", encoding="utf-8") as fh:
        fh.write(doc)
    n_tab = body.count("<table>")
    n_img = body.count("<figure>")
    print(f"wrote {DST}")
    print(f"  tables: {n_tab}   figures: {n_img}   "
          f"headings: {body.count('<h2>') + body.count('<h3>')}")


if __name__ == "__main__":
    main()
