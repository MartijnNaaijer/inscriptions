"""Phase 5, step 1: render pages of Aḥituv, Echoes from the Past (2008) as images.

The PDF is a scan whose OCR text layer has unusable Hebrew, so the diplomatic transcriptions
are read from page images. This renders printed pages to source/ahituv_pages/p<page>.png
(not published: the book is under copyright).

Printed page + 11 = page index in the PDF.

Usage:
    python programs/05_render_pages.py 19 22-24 ...    (printed page numbers or ranges)
    options: --dpi 200 (default), --pdf <path>
"""

import os
import sys

import fitz  # PyMuPDF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'source', 'ahituv_pages')
PDF = r'D:\boeken\BoekenHebreeuws\AhituvEchoes from the Past.pdf'
OFFSET = 11


def pages(args):
    for a in args:
        lo, _, hi = a.partition('-')
        yield from range(int(lo), int(hi or lo) + 1)


def main():
    args = sys.argv[1:]
    dpi, pdf = 200, PDF
    if '--dpi' in args:
        i = args.index('--dpi'); dpi = int(args[i + 1]); del args[i:i + 2]
    if '--pdf' in args:
        i = args.index('--pdf'); pdf = args[i + 1]; del args[i:i + 2]
    os.makedirs(OUT, exist_ok=True)
    doc = fitz.open(pdf)
    for p in pages(args):
        path = os.path.join(OUT, f'p{p:03d}.png')
        doc[p + OFFSET].get_pixmap(dpi=dpi).save(path)
        print(path)


if __name__ == '__main__':
    main()
