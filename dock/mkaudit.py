"""Render AUDIT-2P.md to a two-page PDF.

Same renderer and page geometry as the manuscript, so the attachment looks like
the paper it belongs to. Chrome is the only PDF engine on this machine; it writes
the file and then hangs, so the process is killed once the output stops growing.

    python3 mkaudit.py
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from mkhtml import CSS, render  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SRC = os.path.join(ROOT, "AUDIT-2P.md")
HTML = os.path.join(ROOT, "AUDIT-2P.html")
PDF = os.path.join(ROOT, "AUDIT-2P.pdf")

EXTRA = """
body { font-size: 9.6pt; line-height: 1.38; }
h1 { font-size: 15pt; margin-bottom: 12pt; }
h2 { font-size: 11pt; margin: 13pt 0 5pt 0; }
table { font-size: 8pt; }
"""


def main():
    with open(SRC, encoding="utf-8") as fh:
        md = fh.read()
    body = render(md)
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Audit: is plantainoside an inhibitor of UXS1?</title>
<style>{CSS}{EXTRA}</style></head>
<body>
{body}
</body></html>
"""
    with open(HTML, "w", encoding="utf-8") as fh:
        fh.write(doc)

    if os.path.exists(PDF):
        os.remove(PDF)
    proc = subprocess.Popen(
        [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
         "--user-data-dir=/tmp/chromeprof-audit", "--virtual-time-budget=6000",
         "--no-pdf-header-footer", f"--print-to-pdf={PDF}", f"file://{HTML}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + 50
    last = -1
    while time.time() < deadline:
        size = os.path.getsize(PDF) if os.path.exists(PDF) else 0
        if size > 0 and size == last:
            break
        last = size
        time.sleep(1)
    time.sleep(1)
    proc.kill()

    import pymupdf
    d = pymupdf.open(PDF)
    print(f"wrote {PDF}  ({os.path.getsize(PDF) / 1024:.0f} KB, {d.page_count} pages)")


if __name__ == "__main__":
    main()
