#!/usr/bin/env python3
"""
OCR text extraction from a PDF using Tesseract.

Renders each page to a 300 DPI image via PyMuPDF (fitz), then runs Tesseract
OCR. Outputs page-delimited plain text to stdout.

Usage:
    python ocr_extract.py input.pdf              # default (PSM 3 - auto)
    python ocr_extract.py input.pdf --psm 6      # uniform block mode (better for dense math)
    python ocr_extract.py input.pdf --dpi 300    # custom DPI
    python ocr_extract.py input.pdf --pages 1-5  # specific page range

Requires:
    pip install pymupdf pytesseract pillow
    System: tesseract-ocr (brew install tesseract / apt install tesseract-ocr)
"""

import argparse
import sys

try:
    import fitz  # PyMuPDF — used only to render pages to images
except ImportError:
    print("Error: PyMuPDF not installed. Run: pip install pymupdf", file=sys.stderr)
    sys.exit(1)

try:
    import pytesseract
    from PIL import Image
    import io
except ImportError:
    print("Error: pytesseract or Pillow not installed.", file=sys.stderr)
    print("Run: pip install pytesseract pillow", file=sys.stderr)
    sys.exit(1)


def parse_page_range(range_str, total_pages):
    """Parse a page range like '1-5' or '3' into a list of 0-indexed page numbers."""
    pages = []
    for part in range_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            pages.extend(range(int(start) - 1, int(end)))
        else:
            pages.append(int(part) - 1)
    return [p for p in pages if 0 <= p < total_pages]


def extract_text(pdf_path, dpi=300, psm=3, page_range=None):
    """Extract text from a PDF using Tesseract OCR.

    Args:
        pdf_path: Path to the PDF file.
        dpi: Resolution for page rendering (default 300).
        psm: Tesseract Page Segmentation Mode (default 3 = auto).
            6 = uniform block of text (recommended for dense math).
        page_range: Optional list of 0-indexed page numbers.

    Yields:
        (page_number, text) tuples where page_number is 1-indexed.
    """
    doc = fitz.open(pdf_path)
    total_pages = doc.page_count

    pages_to_process = page_range if page_range is not None else range(total_pages)

    for i in pages_to_process:
        page = doc[i]
        pix = page.get_pixmap(dpi=dpi)
        img = Image.open(io.BytesIO(pix.tobytes("png")))

        tesseract_config = f"--psm {psm}"
        text = pytesseract.image_to_string(img, config=tesseract_config)

        yield i + 1, text  # 1-indexed page numbers

    doc.close()


def main():
    parser = argparse.ArgumentParser(
        description="Extract text from a PDF using Tesseract OCR"
    )
    parser.add_argument("pdf", help="Path to the input PDF")
    parser.add_argument(
        "--dpi", type=int, default=300,
        help="Rendering resolution in DPI (default: 300)"
    )
    parser.add_argument(
        "--psm", type=int, default=3,
        help="Tesseract PSM mode (default: 3 = auto; 6 = uniform block)"
    )
    parser.add_argument(
        "--pages", type=str, default=None,
        help="Page range, e.g., '1-5' or '1,3,5-7' (default: all pages)"
    )
    args = parser.parse_args()

    # Validate the PDF opens before processing
    doc = fitz.open(args.pdf)
    total_pages = doc.page_count
    doc.close()

    if args.pages:
        page_range = parse_page_range(args.pages, total_pages)
        if not page_range:
            print(f"Error: no valid pages in range '{args.pages}'", file=sys.stderr)
            sys.exit(1)
    else:
        page_range = None

    for page_num, text in extract_text(args.pdf, args.dpi, args.psm, page_range):
        print(f"=== Page {page_num} ===")
        print(text)


if __name__ == "__main__":
    main()
