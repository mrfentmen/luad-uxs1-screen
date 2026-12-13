#!/usr/bin/env python3
"""Render SCREEN-FAILED.md to a page-numbered PDF.

Same renderer as the manuscript, because the Markdown subset is the same and a
second renderer would be a second thing to be wrong. Chrome writes the PDF; it
does not always exit afterwards, so the process is polled and terminated once the
file stops growing.

    python3 mkscreen.py
"""
import os
import subprocess
import time

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MD = os.path.join(ROOT, "SCREEN-FAILED.md")
HTML = os.path.join(ROOT, "SCREEN-FAILED.html")
PDF = os.path.join(ROOT, "SCREEN-FAILED.pdf")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

import sys
sys.path.insert(0, HERE)
from mkhtml import CSS, render  # noqa: E402

EXTRA = """
@page { size: A4; margin: 11mm 13mm 11mm 13mm; }
body { font-size: 8.7pt; line-height: 1.26; }
h1 { font-size: 15pt; margin-bottom: 1pt; }
h2 { font-size: 10.5pt; margin: 8pt 0 2pt 0; }
p { text-align: left; margin-bottom: 3pt; }
li { margin-bottom: 1pt; }
"""


def build_html():
    with open(MD, encoding="utf-8") as fh:
        body = render(fh.read())
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Why the docking screen failed</title>
<style>{CSS}{EXTRA}</style></head>
<body>
{body}
</body></html>
"""
    with open(HTML, "w", encoding="utf-8") as fh:
        fh.write(doc)
    return body


def print_pdf():
    if os.path.exists(PDF):
        os.remove(PDF)
    # Launch through sh, in the background, exactly as a shell would. A bare
    # Popen of the Chrome binary would return immediately while the app handed
    # off to its updater, and the PDF never appeared.
    cmd = (f'"{CHROME}" --headless=new --disable-gpu --no-sandbox '
           f'--user-data-dir=/tmp/chromeprofScreen2 --virtual-time-budget=8000 '
           f'--no-pdf-header-footer --print-to-pdf="{PDF}" "file://{HTML}" '
           f'>/tmp/screen-chrome.log 2>&1 &')
    subprocess.run(["sh", "-c", cmd], check=False)
    for _ in range(45):
        if os.path.exists(PDF) and os.path.getsize(PDF) > 0:
            break
        time.sleep(1)
    time.sleep(1)
    subprocess.run(["pkill", "-f", "chromeprofScreen2"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stamp():
    doc = fitz.open(PDF)
    n = doc.page_count
    doc.set_metadata({"title": "Why the docking screen failed",
                      "author": "", "producer": "Chrome + PyMuPDF"})
    for i, page in enumerate(doc):
        w, h = page.rect.width, page.rect.height
        label = f"{i + 1} / {n}"
        tw = fitz.get_text_length(label, fontname="helv", fontsize=8)
        page.insert_text(((w - tw) / 2, h - 18), label, fontsize=7,
                         fontname="helv", color=(0.38, 0.38, 0.38))
    tmp = PDF + ".tmp"
    doc.save(tmp, garbage=4, deflate=True)
    doc.close()
    os.replace(tmp, PDF)
    return n


def main():
    body = build_html()
    print(f"wrote {HTML}  ({len(body)} bytes of body)")
    print_pdf()
    if not os.path.exists(PDF):
        log = open("/tmp/screen-chrome.log").read()[-800:]
        raise SystemExit(f"Chrome produced no PDF\n{log}")
    n = stamp()
    print(f"stamped {n} page{'s' if n != 1 else ''} -> {PDF}")
    print(f"  size {os.path.getsize(PDF) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
