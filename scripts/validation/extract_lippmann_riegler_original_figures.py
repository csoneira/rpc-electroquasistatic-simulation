#!/usr/bin/env python3
from __future__ import annotations

"""Extract the original Lippmann-Riegler-Kalweit high-rate plots.

Source: the open RPC 2005 author presentation hosted on Christian Lippmann's
GSI page. Slides 15 and 16 contain the constant-charge and field-dependent
rate-effect plots that underlie the published Fig. 3 comparison.
"""

from pathlib import Path
import urllib.request

import fitz  # PyMuPDF

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "publication" / "mariana_presentation_results"
DEBUG = REPO / "results" / "validation" / "lippmann_riegler_reference"

SOURCE_URL = "https://web-docs.gsi.de/~lippmann/files/presentations/rpc-2005.pdf"


def render(page: fitz.Page, clip: fitz.Rect, target: Path, zoom: float = 3.0) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
    pix.save(target)


def likely_plot_clip(page: fitz.Page) -> fitz.Rect:
    """Prefer the largest substantial embedded image; otherwise use slide body."""
    candidates: list[fitz.Rect] = []
    page_area = page.rect.width * page.rect.height
    for image in page.get_images(full=True):
        xref = image[0]
        for rect in page.get_image_rects(xref):
            area = rect.width * rect.height
            if rect.width > 120 and rect.height > 80 and area > 0.08 * page_area:
                candidates.append(rect)

    if candidates:
        rect = max(candidates, key=lambda r: r.width * r.height)
        margin = 8.0
        return fitz.Rect(
            max(page.rect.x0, rect.x0 - margin),
            max(page.rect.y0, rect.y0 - margin),
            min(page.rect.x1, rect.x1 + margin),
            min(page.rect.y1, rect.y1 + margin),
        )

    # Vector-graphics fallback: omit the PowerPoint title/footer and retain the
    # central figure body.
    r = page.rect
    return fitz.Rect(r.x0 + 0.06 * r.width, r.y0 + 0.15 * r.height,
                     r.x1 - 0.06 * r.width, r.y1 - 0.10 * r.height)


def main() -> None:
    request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        pdf_bytes = response.read()

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if len(doc) < 16:
        raise RuntimeError(f"unexpected RPC 2005 presentation length: {len(doc)} pages")

    # PDF indices 14 and 15 correspond to slides 15 and 16.
    specs = [
        (14, "06_riegler_original_constant_q.png"),
        (15, "06_riegler_original_field_dependent_q.png"),
    ]

    DEBUG.mkdir(parents=True, exist_ok=True)
    for page_index, filename in specs:
        page = doc[page_index]
        render(page, likely_plot_clip(page), OUT / filename)
        render(page, page.rect, DEBUG / f"rpc2005_slide_{page_index + 1:02d}_full.png", zoom=2.0)

    (DEBUG / "source.txt").write_text(
        "C. Lippmann, W. Riegler, A. Kalweit, Rate Effects in Resistive Plate Chambers\n"
        "RPC 2005 author presentation, slides 15-16\n"
        f"{SOURCE_URL}\n",
        encoding="utf-8",
    )

    print(OUT / "06_riegler_original_constant_q.png")
    print(OUT / "06_riegler_original_field_dependent_q.png")


if __name__ == "__main__":
    main()
