#!/usr/bin/env python3
from __future__ import annotations

"""Extract the original Lippmann-Riegler-Kalweit high-rate validation plots.

Source: the open RPC 2005 author presentation hosted on Christian Lippmann's
GSI page. Slides 15 and 16 contain the constant-charge and field-dependent
rate-effect plots that underlie the published Fig. 3 comparison.
"""

from pathlib import Path
import urllib.request

import fitz  # PyMuPDF

REPO = next(
    parent for parent in Path(__file__).resolve().parents if (parent / "pyproject.toml").is_file()
)
OUT = REPO / "results" / "lippmann_riegler" / "literature_validation"
DEBUG = OUT / "lippmann_riegler_reference"

SOURCE_URL = "https://web-docs.gsi.de/~lippmann/files/presentations/rpc-2005.pdf"


def render(page: fitz.Page, clip: fitz.Rect, target: Path, zoom: float = 3.0) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
    pix.save(target)


def validation_plot_clip(page: fitz.Page) -> fitz.Rect:
    """Crop exactly the lower-right DC-versus-MC comparison panel."""
    r = page.rect
    return fitz.Rect(
        r.x0 + 0.48 * r.width,
        r.y0 + 0.505 * r.height,
        r.x0 + 0.92 * r.width,
        r.y0 + 0.93 * r.height,
    )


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
        render(page, validation_plot_clip(page), OUT / filename)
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
