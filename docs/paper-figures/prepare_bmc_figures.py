"""Set figure files to 170 mm and export 300-dpi PNGs from the figure PDFs."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import re

import pymupdf


WIDTH_MM = 170
WIDTH_PT = WIDTH_MM * 72 / 25.4
DPI = 300
ARTWORKS = tuple(f"figure-{i:02d}" for i in range(1, 6)) + tuple(f"figure-s{i}" for i in range(1, 6))


def normalize_pdf(path):
    pending = path.with_suffix(".physical.pdf")
    with pymupdf.open(path) as source:
        assert len(source) == 1, path
        bounds = source[0].rect
        if abs(bounds.width - WIDTH_PT) < .01:
            return
        with pymupdf.open() as artwork:
            page = artwork.new_page(width=WIDTH_PT, height=WIDTH_PT * bounds.height / bounds.width)
            page.show_pdf_page(page.rect, source, 0)
            metadata = {k: v for k, v in source.metadata.items() if k not in {"format", "encryption"} and v}
            artwork.set_metadata(metadata)
            artwork.save(pending, garbage=4, deflate=True)
    pending.replace(path)


def normalize_svg(path, height_mm):
    source = path.read_text(encoding="utf-8")
    header = re.search(r"<svg\b[^>]*>", source)
    if header is None or not re.search(r"\bviewBox=", header.group()):
        raise ValueError(f"{path.name} must have an SVG viewBox")
    root = header.group()
    for attribute, value in (("width", f"{WIDTH_MM}mm"), ("height", f"{height_mm:.5f}mm")):
        root, count = re.subn(rf'\b{attribute}="[^"]+"', f'{attribute}="{value}"', root, count=1)
        if count != 1:
            raise ValueError(f"Missing SVG {attribute} on {path.name}")
    if root != header.group():
        path.write_text(source[:header.start()] + root + source[header.end():], encoding="utf-8", newline="\n")


def analyze(page):
    scale = WIDTH_PT / page.rect.width
    text = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
    spans = [span for block in text["blocks"] for line in block.get("lines", ())
             for span in line["spans"] if span["text"].strip()]
    strokes = [path["width"] * scale for path in page.get_drawings() if path.get("color") and path.get("width")]
    images = page.get_image_info()
    effective_dpi = []
    for item in images:
        bbox = pymupdf.Rect(item["bbox"])
        effective_dpi.append(72 / scale * min(item["width"] / bbox.width, item["height"] / bbox.height))
    fonts = {font[0]: font[3] for font in page.get_fonts()}
    return spans, strokes, effective_dpi, fonts


def prepare(directory, selected, audit_only):
    for stem in selected:
        vector = directory / (stem + ".pdf")
        if not audit_only:
            normalize_pdf(vector)
        with pymupdf.open(vector) as doc:
            page = doc[0]
            height_mm = WIDTH_MM * page.rect.height / page.rect.width
            spans, strokes, image_dpi, fonts = analyze(page)
            sizes = [span["size"] * WIDTH_PT / page.rect.width for span in spans]
            thin = [w for w in strokes if w <= .25]
            small = [(round(size, 2), span["text"]) for span, size in zip(spans, sizes) if size < 7.99]
            pale = Counter(f"#{span['color']:06x}" for span in spans if max((span["color"] >> i) & 255 for i in (0, 8, 16)) > 64)
            nonembedded = [name for xref, name in fonts.items() if not doc.extract_font(xref)[-1]]
            out_of_bounds = [span["text"] for span in spans if not pymupdf.Rect(span["bbox"]) in page.rect]
            raster_dpi = f", photo samples {min(image_dpi):.0f} dpi or higher" if image_dpi else ""
            print(f"{stem}: {height_mm:.1f} mm high; {min(sizes):.2f}–{max(sizes):.2f} pt; "
                  f"thinnest stroke {min(strokes):.2f} pt{raster_dpi}; {len(fonts)} fonts")
            if pale:
                print(f"  Text fills other than dark: {dict(pale)}")
            if audit_only:
                if small or thin or nonembedded or out_of_bounds:
                    print(f"  Small ({len(small)}): {small[:9]}; thin ({len(thin)}): {thin[:4]}; "
                          f"unembedded: {nonembedded}; outside page: {out_of_bounds}")
                continue
            assert not small, (stem, small)
            assert not thin, (stem, thin)
            assert not nonembedded, (stem, nonembedded)
            assert not out_of_bounds, (stem, out_of_bounds)
            assert not image_dpi or min(image_dpi) >= 299, (stem, image_dpi)
            normalize_svg(directory / (stem + ".svg"), height_mm)
            page.get_pixmap(dpi=DPI, alpha=False).save(directory / (stem + ".png"))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("figures", type=Path)
    parser.add_argument("--select", nargs="+", choices=ARTWORKS, default=ARTWORKS)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    prepare(args.figures.resolve(), args.select, args.audit_only)
