"""Write MANUSCRIPT.docx without python-docx.

python-docx is not installed and adding a package for one document is the kind of
thing this project keeps refusing to do. A .docx is a zip of XML, so this writes
the zip: [Content_Types].xml, _rels/.rels, word/document.xml, word/_rels/
document.xml.rels, and the figure PNGs in word/media.

Supported: headings, paragraphs with bold/italic/code runs, pipe tables, images
with captions, bullet and numbered lists, blockquotes, rules. Formatting is
direct (no named styles) so the file cannot break because a style is missing.

It reuses the same Markdown subset as mkhtml.py, parsed again rather than
imported, because mkhtml returns finished HTML and refactoring it to expose a
block tree would risk the PDF that already works.

    python3 mkdocx.py
"""
import html
import os
import re
import zipfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "MANUSCRIPT.md")
DST = os.path.join(ROOT, "MANUSCRIPT.docx")

EMU_PER_INCH = 914400
TEXT_WIDTH = 6.35 * EMU_PER_INCH          # A4 minus 2 x 22 mm margins
BODY_PT = 21                               # half-points (10.5 pt)

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')


def esc(s):
    return html.escape(s, quote=False)


# ------------------------------------------------------------------ runs
def runs(text, bold=False, size=BODY_PT, italic=False):
    """Split **bold** and `code` spans into runs."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not part:
            continue
        b, i, mono = bold, italic, False
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            part, b = part[2:-2], True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            part, mono, i = part[1:-1], True, italic
        rpr = []
        if b:
            rpr.append("<w:b/>")
        if i:
            rpr.append("<w:i/>")
        if mono:
            rpr.append('<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/>')
            rpr.append(f'<w:sz w:val="{size - 2}"/>')
        else:
            rpr.append(f'<w:sz w:val="{size}"/>')
        out.append("<w:r><w:rPr>" + "".join(rpr) + "</w:rPr>"
                   f'<w:t xml:space="preserve">{esc(part)}</w:t></w:r>')
    return "".join(out)


def para(text, size=BODY_PT, bold=False, align="both", indent=0,
         space_after=110, italic=False, border_bottom=False):
    ppr = [f'<w:spacing w:after="{space_after}" w:line="264" w:lineRule="auto"/>',
           f'<w:jc w:val="{align}"/>']
    if indent:
        ppr.append(f'<w:ind w:left="{indent}"/>')
    if border_bottom:
        ppr.append('<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" '
                   'w:color="BBBBBB"/></w:pBdr>')
    return "<w:p><w:pPr>" + "".join(ppr) + "</w:pPr>" + runs(
        text, bold=bold, size=size, italic=italic) + "</w:p>"


def heading(text, level):
    size = {1: 34, 2: 26, 3: 22}[level]
    before = {1: 0, 2: 260, 3: 200}[level]
    return (f'<w:p><w:pPr><w:spacing w:before="{before}" w:after="80"/>'
            f'<w:keepNext/></w:pPr>'
            + runs(text, bold=True, size=size) + "</w:p>")


# ------------------------------------------------------------------ images
class Media:
    def __init__(self):
        self.items = []
        self.rels = []

    def add(self, path):
        name = f"image{len(self.items) + 1}.png"
        with Image.open(path) as im:
            w, h = im.size
        self.items.append((name, path))
        rid = f"rId{100 + len(self.items)}"
        self.rels.append((rid, name))
        cy = int(TEXT_WIDTH * h / w)
        return self._drawing(rid, cy, len(self.items))

    def _drawing(self, rid, cy, idx):
        return (
            '<w:p><w:pPr><w:spacing w:before="120" w:after="60"/>'
            '<w:keepNext/></w:pPr><w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{int(TEXT_WIDTH)}" cy="{cy}"/>'
            f'<wp:docPr id="{idx}" name="Figure {idx}"/>'
            '<a:graphic><a:graphicData '
            'uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{idx}" name="image{idx}.png"/>'
            '<pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/>'
            '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            '<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
            f'<a:ext cx="{int(TEXT_WIDTH)}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic></wp:inline>'
            '</w:drawing></w:r></w:p>')


# ------------------------------------------------------------------ tables
def table(head, body):
    width = len(head)
    col = int(9360 / width)
    grid = "".join(f'<w:gridCol w:w="{col}"/>' for _ in range(width))

    def cell(text, bold=False):
        return ('<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>'
                '<w:p><w:pPr><w:spacing w:after="20"/></w:pPr>'
                + runs(text, bold=bold, size=17) + "</w:p></w:tc>")

    rows = ["<w:tr>" + "".join(cell(c, True) for c in head) + "</w:tr>"]
    for r in body:
        r = (r + [""] * width)[:width]
        rows.append("<w:tr>" + "".join(cell(c) for c in r) + "</w:tr>")

    borders = "".join(
        f'<w:{s} w:val="single" w:sz="4" w:color="BBBBBB"/>'
        for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    return ('<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/>'
            f"<w:tblBorders>{borders}</w:tblBorders></w:tblPr>"
            f"<w:tblGrid>{grid}</w:tblGrid>" + "".join(rows) + "</w:tbl>"
            '<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')


# ------------------------------------------------------------------ parse
def build(md, media):
    lines = md.split("\n")
    out = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue

        if s.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", s)
            if m:
                src = os.path.join(ROOT, m.group(2))
                out.append(media.add(src))
                i += 1
                continue

        if s == "---":
            out.append(para("", border_bottom=True, space_after=140))
            i += 1
            continue

        if s.startswith("#"):
            m = re.match(r"(#+)\s+(.*)", s)
            out.append(heading(m.group(2), len(m.group(1))))
            i += 1
            continue

        if s.startswith("|") and i + 1 < len(lines) and set(
                lines[i + 1].strip().replace("|", "").replace(":", "")
                .replace("-", "").replace(" ", "")) <= set("-"):
            def cells(line):
                t = line.strip().strip("|")
                return [c.strip() for c in t.split("|")]
            head = cells(lines[i])
            i += 2
            body = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                body.append(cells(lines[i]))
                i += 1
            out.append(table(head, body))
            continue

        if s.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(para(" ".join(buf), size=19, italic=True, indent=360,
                            space_after=140))
            continue

        m_ul = re.match(r"^[-*]\s+", s)
        m_ol = re.match(r"^(\d+)\.\s+", s)
        if m_ul or m_ol:
            ordered = bool(m_ol)
            items = []
            while i < len(lines):
                cur = lines[i]
                st = cur.strip()
                m2 = (re.match(r"^(\d+)\.\s+(.*)", st) if ordered
                      else re.match(r"^[-*]\s+(.*)", st))
                if m2:
                    items.append(m2.group(m2.lastindex))
                    i += 1
                    continue
                if not st:
                    break
                if items and cur[:1] in (" ", "\t"):
                    items[-1] += " " + st
                    i += 1
                    continue
                break
            for n, it in enumerate(items, 1):
                mark = f"{n}. " if ordered else "\u2022 "
                out.append(para(mark + it, indent=300, space_after=60))
            continue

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
        if text.startswith("**Figure"):
            out.append(para(text, size=17, align="left", space_after=200))
        else:
            out.append(para(text))
    return "".join(out)


# ------------------------------------------------------------------ package
CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def main():
    md = open(SRC, encoding="utf-8").read()
    media = Media()
    body = build(md, media)

    sect = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1247" w:right="1247" w:bottom="1247" '
            'w:left="1247" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>')
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           f"<w:document {NS}><w:body>{body}{sect}</w:body></w:document>")

    doc_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<Relationships xmlns="http://schemas.openxmlformats.org/'
                'package/2006/relationships">']
    for rid, name in media.rels:
        doc_rels.append(
            f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/'
            f'officeDocument/2006/relationships/image" Target="media/{name}"/>')
    doc_rels.append("</Relationships>")

    with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("word/document.xml", doc)
        z.writestr("word/_rels/document.xml.rels", "".join(doc_rels))
        for name, path in media.items:
            z.write(path, f"word/media/{name}")

    print(f"wrote {DST}  ({os.path.getsize(DST) / 1e6:.2f} MB)")
    print(f"  images embedded: {len(media.items)}")
    print(f"  paragraphs: {body.count('<w:p>')}")


if __name__ == "__main__":
    main()
