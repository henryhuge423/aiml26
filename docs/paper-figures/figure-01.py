"""Draw the image-led GlauCoDoc overview using the archived HRF pair."""

from __future__ import annotations

from base64 import b64encode
import io
import json
from pathlib import Path
import subprocess
from xml.sax.saxutils import escape

from PIL import Image


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
INKSCAPE = Path("C:/Program Files/Inkscape/bin/inkscape.exe")
WIDTH, HEIGHT = 1400, 775
INK = "#18212B"
MUTED = "#53606D"
LINE = "#CED5DE"
BLUE = "#255DA8"
RUST = "#A6491A"
PAPER = "#FFFFFF"
GOLD = "#FFE78C"


ICONS = {
    "focus": '<path d="M5 15V8h7m20 7V8h-7M5 24v7h7m20-7v7h-7"/><circle cx="18.5" cy="19.5" r="5.2"/><circle cx="18.5" cy="19.5" r="1.1" fill="currentColor" stroke="none"/>',
    "exposure": '<circle cx="18" cy="19" r="6"/><path d="M18 4v5m0 20v5M3 19h5m20 0h5M7 8l4 4m14 14 4 4M7 30l4-4M25 12l4-4"/>',
    "framing": '<path d="M4 13V6h7m22 7V6h-7M4 25v7h7m22-7v7h-7M8 19q10-13 21 0-11 13-21 0Z"/><circle cx="18.5" cy="19" r="3.4"/>',
    "camera": '<rect x="3" y="10" width="31" height="21" rx="3"/><path d="m11 10 3-5h10l3 5m-20 5h3"/><circle cx="19" cy="21" r="6"/>',
    "check": '<rect x="8" y="5" width="21" height="28" rx="3"/><path d="m13 20 4 4 8-9"/>',
    "exam": '<rect x="8" y="5" width="21" height="28" rx="3"/><path d="M18.5 13v12m-6-6h12"/>',
    "review": '<circle cx="18" cy="12" r="5"/><path d="M6 31v-2c0-5 5-10 12-10s12 5 12 10v2Z"/>',
}


class Diagram:
    def __init__(self):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
            '<title>GlauCoDoc: from retinal capture to action and screening</title>',
            '<desc>An archived HRF pair brackets the two feature streams and a schematic '
            'comparison of action rankings. A separate workflow illustrates the offline screening prototype.</desc>',
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
            f'markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{MUTED}"/></marker>'
            '<marker id="blue-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
            f'markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="{BLUE}"/></marker></defs>',
            '<g font-family="Arial, Liberation Sans, sans-serif">',
        ]
        self.rect(0, 0, WIDTH, HEIGHT, PAPER)

    def add(self, markup):
        self.parts.append(markup)

    def rect(self, x, y, width, height, color, *, stroke="none", sw=1.5, rx=0):
        self.add(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{rx}" '
                 f'fill="{color}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, label, size=24, *, color=INK, weight=400, anchor="start"):
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                 f'text-anchor="{anchor}" fill="{color}">{escape(label)}</text>')

    def path(self, d, *, color=MUTED, sw=2, arrow=False, dash=None):
        marker = "blue-arrow" if color == BLUE else "arrow"
        tail = f' marker-end="url(#{marker})"' if arrow else ""
        if dash:
            tail += f' stroke-dasharray="{dash}"'
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" '
                 f'stroke-linejoin="round" stroke-linecap="round"{tail}/>')

    def image(self, rgb, x, y, width):
        rgb = rgb.copy()
        rgb.thumbnail((640, 640), Image.Resampling.LANCZOS)
        raw = io.BytesIO()
        rgb.save(raw, format="JPEG", quality=92, subsampling=0, optimize=True)
        data = b64encode(raw.getvalue()).decode("ascii")
        self.add(f'<image x="{x}" y="{y}" width="{width}" height="{width}" '
                 f'xlink:href="data:image/jpeg;base64,{data}"/>')

    def icon(self, key, x, y, width, color=MUTED):
        scale = width / 37
        self.add(f'<g transform="translate({x},{y}) scale({scale})" color="{color}" '
                 f'fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" '
                 f'stroke-linecap="round">{ICONS[key]}</g>')

    def panel(self, letter, x, y, title):
        self.text(x, y, letter, 34, weight=700)
        self.text(x + 38, y, title, 30, weight=700)

    def score_bar(self, x, y, length, p, cutoff, label, color):
        self.rect(x, y, length, 7, LINE, rx=3.5)
        self.path(f"M{x + length * cutoff},{y - 5}v17", color=MUTED, sw=1.6)
        self.add(f'<circle cx="{x + length * p}" cy="{y + 3.5}" r="7" '
                 f'fill="{color}" stroke="white" stroke-width="1.4"/>')
        self.text(x, y + 36, f"{p:.3f} · {label}", 24, color=color, weight=700)

    def write(self, target):
        self.parts.extend(["</g>", "</svg>"])
        target.write_text("\n".join(self.parts), encoding="utf-8")


def square(image):
    margin = (image.width - image.height) // 2
    return image.crop((margin, 0, margin + image.height, image.height)), margin


def neural_layers(fig, x, y, width=80):
    for delta, fill in ((19, "#D9DEE5"), (10, "#E8ECF0"), (0, "#F5F6F8")):
        fig.rect(x + delta, y - delta * .45, width, 47, fill, stroke=MUTED, sw=1.2, rx=3)
    fig.path(f"M{x+13},{y+14}h{width - 26}m-{width-26},9h{width - 26}m-{width-26},9h{width - 26}",
             color="#939EAB", sw=1.2)


def draw_replay(fig, low, high, case):
    fig.panel("a", 42, 47, "Read the first photograph")
    fig.panel("b", 550, 47, "Choose the next capture")
    fig.path("M42,64H1358", color=LINE, sw=1.5)
    first, second = case["first"], case["second"]
    left, top, side = 43, 116, 239
    low_square, margin = square(low)
    high_square, _ = square(high)
    fig.text(left, 101, "Lower-quality view", 25, weight=700)
    fig.image(low_square, left, top, side)
    roi = first["active_quality"]["disc_box"]
    x0, y0, x1, y1 = roi
    scale = side / low_square.width
    ox = left + (x0 - margin) * scale
    oy = top + y0 * scale
    rs = (x1 - x0) * scale
    fig.rect(ox, oy, rs, rs, "none", stroke=GOLD, sw=2.5)

    fig.path(f"M{ox + rs},{oy} 339,100M{ox + rs},{oy + rs} 339,235",
             color="#B9934F", sw=1.6)
    fig.image(low.crop(tuple(roi)), 339, 100, 135)
    fig.rect(339, 100, 135, 135, "none", stroke=GOLD, sw=2.5)
    center_x, center_y = 406.5, 167.5
    for radius in (19, 38):
        fig.add(f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" fill="none" '
                 f'stroke="#FFF1C4" stroke-width="1.3" stroke-dasharray="4 3"/>')
    fig.text(402, 262, "Disc crop 128 × 128", weight=700, anchor="middle")
    fig.text(406, 291, "28 local features", anchor="middle")
    fig.path("M284,318H335", arrow=True)
    neural_layers(fig, 349, 314, 90)
    fig.text(406, 391, "EfficientNet-B0", weight=700, anchor="middle")
    fig.text(406, 421, "320 × 320 frame", anchor="middle")
    fig.text(406, 450, "Score + embedding", anchor="middle")

    fig.text(890, 101, "Schematic ranks", 25, weight=700, anchor="middle")
    centers = (781, 894, 1007)
    for x, (icon, name) in zip(centers, (("focus", "Refocus"), ("exposure", "Exposure"), ("framing", "Reframe"))):
        fig.icon(icon, x - 20, 111, 40, INK)
        fig.text(x, 174, name, 24, weight=700, anchor="middle")
    for y in (194, 265, 338):
        fig.path(f"M552,{y}H1048", color=LINE, sw=1.1)
    for y, title, metric, color, shape, order in (
        (197, ("Image detail", "prioritization"), "↑ local SSIM", RUST, "square", (1, 2, 3)),
        (273, ("Diagnostic", "prioritization"), "↓ Brier loss", BLUE, "circle", (2, 1, 3)),
    ):
        fig.path(f"M553,{y + 12}v37", color=color, sw=3)
        for line_y, line in zip((y + 18, y + 38), title):
            fig.text(563, line_y, line, 24, weight=700)
        fig.text(563, y + 59, metric)
        for cx, rank in zip(centers, order):
            fill = ("#E6EFFB" if color == BLUE else "#F9E8D9") if rank == 1 else PAPER
            stroke = color if rank == 1 else LINE
            if shape == "square":
                fig.rect(cx - 20, y + 11, 40, 40, fill, stroke=stroke, sw=2, rx=4)
            else:
                fig.add(f'<circle cx="{cx}" cy="{y + 31}" r="20" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
            fig.text(cx, y + 40, str(rank), 25,
                     weight=700 if rank == 1 else 400, anchor="middle")
    fig.path("M475,178H517V227H544", arrow=True)
    fig.path("M517,227V304H544", arrow=True)
    fig.path("M458,335H501V319H544", arrow=True)
    fig.text(801, 370, "Same capture budget", 24, anchor="middle")

    x2 = 1119
    fig.text(x2, 101, "Higher-quality view", 25, weight=700)
    fig.image(high_square, x2, top, side)
    fig.path("M1054,305H1111", sw=2, arrow=True, dash="3 5")
    fig.score_bar(left, 367, side, first["disease"]["score"], first["disease"]["threshold"],
                  "Above cutoff", color=INK)
    fig.score_bar(x2, 367, side, second["disease"]["score"], second["disease"]["threshold"],
                  "Below cutoff", color=INK)
    fig.path("M1238,419V474H170V419", color=BLUE, sw=2, arrow=True, dash="5 5")
    fig.rect(533, 453, 415, 42, PAPER)
    fig.text(741, 481, "Reassess after retake", 25, weight=700, anchor="middle")


def draw_prototype(fig, low, high):
    top = 509
    fig.path(f"M42,{top}H1358", color=LINE, sw=1.4)
    fig.panel("c", 42, 551, "Offline workbench prototype")

    fig.icon("camera", 87, 586, 73, INK)
    fig.text(124, 689, "Guide capture", 25, weight=700, anchor="middle")
    fig.text(124, 719, "SSIM gain /", anchor="middle")
    fig.text(124, 747, "recenter", anchor="middle")

    a, _ = square(low)
    b, _ = square(high)
    fig.image(a, 275, 590, 68)
    fig.rect(273, 588, 72, 72, "none", stroke=PAPER, sw=3)
    fig.image(b, 295, 597, 68)
    fig.rect(293, 595, 72, 72, "none", stroke=INK, sw=2.5)
    fig.text(319, 689, "Keep one photo", 25, weight=700, anchor="middle")
    fig.text(319, 719, "Readability /", anchor="middle")
    fig.text(319, 747, "sharpness", anchor="middle")

    fig.path("M171,631H259", arrow=True)
    fig.path("M376,631H480", arrow=True)
    neural_layers(fig, 500, 605, 91)
    fig.path("M618,629H650", arrow=True)
    neural_layers(fig, 672, 605, 91)
    fig.text(551, 689, "Robust-B0", 25, weight=700, anchor="middle")
    fig.text(722, 689, "ResNet-50", 25, weight=700, anchor="middle")
    fig.text(638, 719, "Full-frame reader", anchor="middle")
    fig.text(638, 747, "Bounded logit update", anchor="middle")

    fig.path("M793,631H858V579H1264", sw=1.8)
    for x, key, label in ((942, "check", "Follow-up"),
                          (1099, "exam", "Further exam"),
                          (1264, "review", "Specialist review")):
        fig.path(f"M{x},579V590", sw=1.8, arrow=True)
        fig.icon(key, x - 31, 590, 62, INK)
        if key == "review":
            fig.text(x, 689, "Specialist", 25, weight=700, anchor="middle")
            fig.text(x, 719, "review", 25, weight=700, anchor="middle")
        else:
            fig.text(x, 689, label, 25, weight=700, anchor="middle")


def main():
    data_path = ROOT / "runs/active_capture_20261201/website-data.json"
    archive = json.loads(data_path.read_text(encoding="utf-8"))
    case = next(row for row in archive["cases"] if (row["source"], row["pair_id"]) == ("HRF same-eye", "11"))
    directory = ROOT / "data/review/capture-disc-20261130/images"
    with Image.open(directory / "F143.png") as image:
        low = image.convert("RGB")
    with Image.open(directory / "F051.png") as image:
        high = image.convert("RGB")
    diagram = Diagram()
    draw_replay(diagram, low, high, case)
    draw_prototype(diagram, low, high)
    target = OUT / "figure-01.svg"
    diagram.write(target)
    for extension, options in [("pdf", []), ("png", ["--export-width=3360"])]:
        output = target.with_suffix(f".{extension}")
        subprocess.run([str(INKSCAPE), str(target), f"--export-filename={output}", *options], check=True)


if __name__ == "__main__":
    main()
