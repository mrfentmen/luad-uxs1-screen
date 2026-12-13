"""Add a running header and page numbers to MANUSCRIPT.pdf.

Chrome's print-to-PDF cannot do margin boxes, and the default Chrome header puts
the local file:// path across the top of every page, which is not what a paper
should look like. PyMuPDF is already installed, so the cleanest fix is to stamp
the finished PDF: content stays where Chrome put it, and the furniture goes in
the margins it already reserved.

Page 1 gets no header — it has the title.

    python3 stamp_pdf.py
"""
import os
import shutil

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, "..", "MANUSCRIPT.pdf"))
RUNNING = "A virtual screen that measured its own failure"
GREY = (0.38, 0.38, 0.38)


def main():
    doc = fitz.open(PDF)
    n = doc.page_count
    for i, page in enumerate(doc):
        w, h = page.rect.width, page.rect.height
        if i > 0:
            page.insert_text((52, 32), RUNNING, fontsize=7.2,
                             fontname="helv", color=GREY)
            page.draw_line(fitz.Point(52, 37), fitz.Point(w - 52, 37),
                           color=(0.78, 0.78, 0.78), width=0.4)
        label = f"{i + 1} / {n}"
        tw = fitz.get_text_length(label, fontname="helv", fontsize=8)
        page.insert_text(((w - tw) / 2, h - 26), label, fontsize=8,
                         fontname="helv", color=GREY)

    tmp = PDF + ".tmp"
    doc.save(tmp, garbage=4, deflate=True)
    doc.close()
    shutil.move(tmp, PDF)

    doc = fitz.open(PDF)
    print(f"stamped {doc.page_count} pages -> {PDF}")
    print(f"  size {os.path.getsize(PDF) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
