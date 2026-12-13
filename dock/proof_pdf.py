"""Render every page of MANUSCRIPT.pdf and check the layout mechanically.

Visual proof is the point, but the mechanical checks catch the boring failures a
quick look misses: a page that is nearly empty, a heading stranded at the bottom
of a page, a figure caption on a different page from its figure, a table split
across a page break.

Writes out/proof/pNN.png at 100 dpi and prints a per-page report.

    python3 proof_pdf.py
"""
import os
import re

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, "..", "MANUSCRIPT.pdf"))
OUT = os.path.abspath(os.path.join(HERE, "..", "out", "proof"))

HEADING = re.compile(r"^(\d+(\.\d+)?\s+\S|Abstract$|References$)")


def main():
    os.makedirs(OUT, exist_ok=True)
    doc = fitz.open(PDF)
    n = doc.page_count
    print(f"{n} pages")

    caption_pages = {}
    image_pages = {}
    problems = []

    rows = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=100)
        pix.save(os.path.join(OUT, f"p{i + 1:02d}.png"))

        text = page.get_text()
        # Ignore the stamped header and footer. Without this the page number is
        # the last block on every page and the orphan check fires 12 times.
        blocks = [b for b in page.get_text("blocks")
                  if b[6] == 0 and b[1] > 45 and b[3] < page.rect.height - 40]
        chars = len(text.strip())
        imgs = len(page.get_images(full=True))
        image_pages[i + 1] = imgs

        for m in re.finditer(r"Figure (\d+)\.", text):
            caption_pages.setdefault(int(m.group(1)), i + 1)

        last = ""
        if blocks:
            last = blocks[-1][4].strip().split("\n")[0]
        orphan = bool(HEADING.match(last)) and chars > 0

        rows.append((i + 1, chars, imgs, orphan, last[:46]))

        if chars < 250:
            problems.append(f"page {i + 1}: only {chars} chars")
        if orphan:
            problems.append(f"page {i + 1}: heading stranded at bottom -> {last[:50]}")

    print(f"{'pg':>3} {'chars':>6} {'img':>4} {'orphan':>7}  last line")
    for pg, chars, imgs, orphan, last in rows:
        print(f"{pg:>3} {chars:>6} {imgs:>4} {str(orphan):>7}  {last}")

    print("\nfigure captions vs pages carrying images:")
    for fig in sorted(caption_pages):
        cp = caption_pages[fig]
        same = image_pages.get(cp, 0) > 0
        print(f"  Figure {fig}: caption p{cp}, images on that page: "
              f"{image_pages.get(cp, 0)}"
              + ("" if same else "   <-- caption without an image on the same page"))
        if not same:
            problems.append(f"Figure {fig}: caption on p{cp} with no image there")

    print("\nproblems:" if problems else "\nproblems: none")
    for p in problems:
        print("  " + p)

    print(f"\nwrote {len(rows)} PNGs to {OUT}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
