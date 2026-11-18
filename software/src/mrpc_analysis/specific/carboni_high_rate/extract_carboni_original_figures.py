#!/usr/bin/env python3
from __future__ import annotations

"""Extract Carboni et al. Figs. 5 and 6 from the open author preprint.

The source is the open-access LHCb-Muon 2002-069 author manuscript hosted by the
University of Padua repository. We retain the published figure appearance and
crop only the two figure panels/captions needed for the Mariana presentation.
"""

from pathlib import Path
import urllib.request

import fitz  # PyMuPDF
from PIL import Image, ImageChops

REPO = next(
    parent for parent in Path(__file__).resolve().parents if (parent / "pyproject.toml").is_file()
)
OUT = REPO / "results" / "carboni_high_rate" / "validation"
DEBUG = OUT / "carboni_reference"

SOURCE_URL = (
    "https://www.research.unipd.it/retrieve/"
    "3d61a758-e9cd-44a8-a6d3-daee520233cb/lhcb-2002-069.pdf"
)


def caption_block(page: fitz.Page, label: str) -> tuple[float, float, float, float]:
    matches = []
    for block in page.get_text("blocks"):
        text = block[4].replace("\n", " ")
        if label in text:
            matches.append(block)
    if len(matches) != 1:
        raise RuntimeError(f"expected one caption block containing {label!r}, found {len(matches)}")
    b = matches[0]
    return float(b[0]), float(b[1]), float(b[2]), float(b[3])


def trim_white_margin(path: Path, margin_px: int = 24) -> None:
    """Remove only empty white exterior margin from a rendered paper figure."""
    with Image.open(path).convert("RGB") as image:
        white = Image.new("RGB", image.size, "white")
        diff = ImageChops.difference(image, white).convert("L")
        # Ignore tiny anti-aliasing/compression deviations from pure white.
        diff = diff.point(lambda p: 255 if p > 8 else 0)
        box = diff.getbbox()
        if box is None:
            raise RuntimeError(f"rendered Carboni crop is blank: {path}")
        left, top, right, bottom = box
        left = max(0, left - margin_px)
        top = max(0, top - margin_px)
        right = min(image.width, right + margin_px)
        bottom = min(image.height, bottom + margin_px)
        image.crop((left, top, right, bottom)).save(path)


def render(page: fitz.Page, clip: fitz.Rect, target: Path, zoom: float = 3.0, *, trim: bool = True) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
    pix.save(target)
    if trim:
        trim_white_margin(target)


def main() -> None:
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "Mozilla/5.0 (Mariana presentation reference extraction)"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        pdf_bytes = response.read()

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if len(doc) <= 10:
        raise RuntimeError(f"Carboni preprint unexpectedly has only {len(doc)} pages")

    # PDF page index 10 contains Fig. 5 followed by Fig. 6.
    page = doc[10]
    cap5 = caption_block(page, "Fig. 5.")
    cap6 = caption_block(page, "Fig. 6.")

    page_rect = page.rect
    x_margin = 22.0

    # Keep the original captions with the crops. The broad PDF clips are then
    # trimmed only at their empty white exterior margins.
    fig5 = fitz.Rect(
        x_margin,
        max(page_rect.y0 + 8.0, 0.0),
        page_rect.x1 - x_margin,
        min(cap5[3] + 4.0, page_rect.y1),
    )
    fig6 = fitz.Rect(
        x_margin,
        max(cap5[3] + 7.0, page_rect.y0),
        page_rect.x1 - x_margin,
        min(cap6[3] + 4.0, page_rect.y1),
    )

    if fig5.height <= 40 or fig6.height <= 40:
        raise RuntimeError(f"invalid Carboni crop geometry: fig5={fig5}, fig6={fig6}")

    render(page, fig5, OUT / "06_carboni_original_fig5.png")
    render(page, fig6, OUT / "06_carboni_original_fig6.png")

    DEBUG.mkdir(parents=True, exist_ok=True)
    render(page, page_rect, DEBUG / "carboni_preprint_page11.png", zoom=2.0, trim=False)

    (DEBUG / "source.txt").write_text(
        "Carboni et al., A model for RPC detectors operating at high rate\n"
        "LHCb-Muon 2002-069, open author preprint\n"
        f"{SOURCE_URL}\n"
        "Extracted figures: Fig. 5 and Fig. 6 from PDF page index 10.\n",
        encoding="utf-8",
    )

    print(OUT / "06_carboni_original_fig5.png")
    print(OUT / "06_carboni_original_fig6.png")


if __name__ == "__main__":
    main()
