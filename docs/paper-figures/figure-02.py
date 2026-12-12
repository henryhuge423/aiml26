"""Render the optic-disc features, retake trade-off, and policy selection."""

from base64 import b64encode
from html import escape
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image


OUTPUT = Path(__file__).resolve().parent
PROJECT = OUTPUT.parents[1]
STUDY = PROJECT / "runs/task_capture_20261201/training-summary.json"
ARCHIVE = PROJECT / "runs/active_capture_20261201/website-data.json"
PHOTO = PROJECT / "data/review/capture-disc-20261130/images/F051.png"
INKSCAPE = Path("C:/Program Files/Inkscape/bin/inkscape.exe")

INK, RULE, GRID = "#101828", "#B0BDCB", "#DCE3EB"
ORANGE, COBALT, PURPLE = "#D14D16", "#1459D1", "#763DC2"
REGIONS = ("#E12A8B", "#00B092", "#FFAB22", "#6554DA")
WIDTH, HEIGHT = 1440, 738
# At 170 mm wide, 26 SVG units correspond to 8.7 pt in print.
BODY, AXIS, PANEL_TITLE, PANEL_LETTER = 26, 28, 32, 36
FEATURE_GLYPHS = (
    "M2 10h14 M9 5v10",
    "M2 12V7 M9 12V3 M16 12V9 M2 15h14",
    "M2 13l3-8 3 9 3-10 3 9 2-4",
    "M9 3a6 6 0 1 1 0 12a6 6 0 1 1 0-12 M9 3v12 M9 5l-5 5 M9 9l-4 4",
    "M2 5V2h14v3 M9 5v11 M4 12l5-7 5 7",
    "M2 4l7 10 7-10",
    "M2 5h14v9H2Z M9 5v9 M12 7v5",
)

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    f'width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
    'role="img" aria-labelledby="title description">',
    '<title id="title">Optic-disc features, retake trade-off, and policy selection</title>',
    '<desc id="description">An archived optic-disc photograph illustrates four masks. '
    'Plots compare hypothetical retake outcomes and reader scores, then show observed errors '
    'for six acquisition-policy configurations.</desc>',
]


def label(x, y, value, size=BODY, *, bold=False, anchor="start"):
    parts.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{INK}" '
        f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(value)}</text>'
    )


def rect(x, y, width, height, fill, *, stroke="none", radius=0, opacity=1):
    parts.append(
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
        f'fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width="1.5"/>'
    )


def line(x1, y1, x2, y2, *, color=RULE, width=1.5, dash=None):
    pattern = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="{width}"{pattern}/>'
    )


def dot(x, y, radius, fill, *, stroke="none", width=1.5, dash=None, opacity=1):
    pattern = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}" fill-opacity="{opacity}" '
        f'stroke="{stroke}" stroke-width="{width}"{pattern}/>'
    )


def diamond(x, y, radius, fill):
    parts.append(
        f'<path d="M{x},{y-radius} L{x+radius},{y} L{x},{y+radius} L{x-radius},{y} Z" '
        f'fill="{fill}" stroke="#FFFFFF" stroke-width="2"/>'
    )


def panel(x, y, letter, name):
    label(x, y, letter, PANEL_LETTER, bold=True)
    label(x + 44, y, name, PANEL_TITLE, bold=True)


def image_def():
    archive = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    case = next(row for row in archive["cases"] if (row["source"], row["pair_id"]) == ("HRF same-eye", "11"))
    box = case["second"]["active_quality"]["disc_box"]
    with Image.open(PHOTO) as photo:
        crop = photo.crop(tuple(box)).convert("RGB")
    crop.thumbnail((560, 560), Image.Resampling.LANCZOS)
    with BytesIO() as data:
        crop.save(data, format="JPEG", quality=93, subsampling=0)
        encoded = b64encode(data.getvalue()).decode("ascii")
    parts.append(f'<defs><image id="disc" width="1" height="1" '
                 f'xlink:href="data:image/jpeg;base64,{encoded}"/></defs>')


def image(x, y, size):
    parts.append(f'<use xlink:href="#disc" transform="translate({x},{y}) scale({size})"/>')


def mask(cx, cy, name, region, color):
    size = 150
    outer = size * 1.10 / 4
    inner = size * 0.55 / 4
    image(cx - size / 2, cy - size / 2, size)
    rect(cx - size / 2, cy - size / 2, size, size, INK, opacity=.28)
    if region in ("top", "bottom"):
        sweep = int(region == "top")
        annulus = (
            f'M{cx-outer},{cy} A{outer},{outer} 0 0 {sweep} {cx+outer},{cy} '
            f'L{cx+inner},{cy} A{inner},{inner} 0 0 {1-sweep} {cx-inner},{cy} Z'
        )
        parts.append(f'<path d="{annulus}" fill="{color}" fill-opacity=".88" '
                     'stroke="#FFFFFF" stroke-width="1.8"/>')
    elif region == "center":
        dot(cx, cy, inner, color, stroke="#FFFFFF", width=1.8, opacity=.88)
    else:
        rect(cx - size / 2, cy - size / 2, size, size, color, stroke=color, opacity=.58)
    if region != "whole":
        dot(cx, cy, outer, "none", stroke="#FFFFFF", width=1.3, dash="3 4")
        dot(cx, cy, inner, "none", stroke="#FFFFFF", width=1.3, dash="3 4")
    rect(cx - size / 2, 227, size, 6, color)
    label(cx, 263, name, bold=True, anchor="middle")


def draw_masks():
    panel(29, 46, "a", "Optic-disc features")
    image(29, 73, 160)
    label(109, 263, "Disc crop", bold=True, anchor="middle")
    line(199, 148, 227, 148, color=INK, width=2.3)
    parts.append('<path d="M218,141 L227,148 L218,155" fill="none" stroke="#101828" stroke-width="2.3"/>')
    for cx, name, region, color in zip(
        (312, 487, 662, 837),
        ("Superior rim", "Inferior rim", "Central disc", "Whole crop"),
        ("top", "bottom", "center", "whole"),
        REGIONS,
    ):
        mask(cx, 148, name, region, color)
    line(932, 68, 932, 267)
    label(981, 94, "7 statistics per mask", bold=True)
    for row, color in enumerate(REGIONS):
        glyph_color = "#FFFFFF" if row in (0, 3) else INK
        for column, glyph in enumerate(FEATURE_GLYPHS):
            x, y = 981 + column * 34, 115 + row * 37
            rect(x, y, 25, 26, color, radius=3)
            parts.append(f'<path d="{glyph}" transform="translate({x+4},{y+4})" fill="none" '
                         f'stroke="{glyph_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    line(1217, 176, 1269, 176, color=INK, width=2.5)
    parts.append('<path d="M1259,168 L1269,176 L1259,184" fill="none" stroke="#101828" stroke-width="2.5"/>')
    label(1344, 174, "28", 42, bold=True, anchor="middle")
    label(1344, 207, "features", bold=True, anchor="middle")


def draw_targets():
    panel(29, 333, "b", "Retake trade-off")
    label(756, 333, "Illustrative eye", bold=True, anchor="end")
    label(29, 391, "Brier gain", AXIS, bold=True)
    label(434, 391, "Reader score", AXIS, bold=True)

    def detail_x(gain):
        return 87 + gain * 12.5

    def brier_y(gain):
        return 620 - gain * 1470

    for gain in (0, .06, .12):
        y = brier_y(gain)
        line(87, y, 387, y, color=GRID)
        label(77, y + 8, f"{gain:.2f}", anchor="end")
    line(87, 422, 87, 620, color=INK, width=1.7)
    line(87, 620, 387, 620, color=INK, width=1.7)
    for gain in (0, 10, 20):
        x = detail_x(gain)
        line(x, 620, x, 627, color=INK, width=1.7)
        label(x, 655, str(gain), anchor="middle")
    label(239, 690, "SSIM gain (points)", AXIS, bold=True, anchor="middle")

    def score_x(score):
        return 448 + (score - .50) * 1480

    initial_score = .54
    threshold = .599103
    cutoff = score_x(threshold)
    label(score_x(initial_score), 441, "0.54", bold=True, anchor="middle")
    label(cutoff + 28, 441, "Cutoff 0.599", bold=True, anchor="middle")
    line(cutoff, 452, cutoff, 604, color=INK, width=2.6, dash="7 5")
    for action, detail, final, score_y, color in (
        ("Refocus", 20, .56, 493, ORANGE),
        ("Exposure", 8, .69, 570, COBALT),
    ):
        gain = (1 - initial_score) ** 2 - (1 - final) ** 2
        x, y = detail_x(detail), brier_y(gain)
        if action == "Exposure":
            diamond(x, y, 14, color)
            label(x + 22, y - 15, action, AXIS, bold=True)
            label(x + 22, y + 25, f"+{detail} / +{gain:.4f}")
        else:
            dot(x, y, 12, color, stroke="#FFFFFF", width=2)
            label(x - 17, y - 34, action, AXIS, bold=True, anchor="end")
            label(x - 17, y - 1, f"+{detail} / +{gain:.4f}", anchor="end")

        line(score_x(.50), score_y, score_x(.705), score_y, color=GRID, width=4)
        line(score_x(initial_score), score_y, score_x(final), score_y, color=color, width=6)
        dot(score_x(initial_score), score_y, 9, "#FFFFFF", stroke=color, width=3)
        if action == "Exposure":
            diamond(score_x(final), score_y, 13, color)
        else:
            dot(score_x(final), score_y, 11, color, stroke="#FFFFFF", width=2)
        label(score_x(final), score_y + 36, f"{final:.2f}", bold=True, anchor="middle")


def draw_selection(records):
    panel(803, 333, "c", "Policy selection")

    def errors_x(count):
        return 982 + 12.7 * (count - 145)

    dot(816, 382, 9.5, COBALT)
    label(834, 390, "Brier gain", bold=True)
    rect(1050, 372, 20, 20, PURPLE)
    label(1079, 390, "Error reduction", bold=True)

    for tick in (145, 150, 155, 160, 165, 170, 175):
        x = errors_x(tick)
        line(x, 419, x, 619, color=GRID)
        label(x, 650, str(tick), anchor="middle")
    line(errors_x(145), 619, errors_x(175), 619, color=INK, width=1.7)

    for key, name, y in (
        ("local", "Local (28)", 443),
        ("local_score", "+ Score (29)", 511),
        ("local_embedding", "+ Embedding", 579),
    ):
        selected = key == "local_embedding"
        if selected:
            rect(795, y - 29, 583, 57, "#E9F0FE", radius=4)
        label(804, y + 8, name, bold=selected)
        brier_errors = records[key, "brier"]["errors"]
        threshold_errors = records[key, "error"]["errors"]
        bx, tx = errors_x(brier_errors), errors_x(threshold_errors)
        line(bx, y - 12, tx, y + 12, color=RULE, width=3)
        dot(bx, y - 13, 9.5, COBALT, stroke="#FFFFFF", width=1.7)
        rect(tx - 9, y + 3, 18, 18, PURPLE, stroke="#FFFFFF")
        label(bx + 16, y - 11, str(brier_errors), bold=selected)
        label(tx + 16, y + 25, str(threshold_errors), bold=selected)

    chosen = records["local_embedding", "brier"]
    other = records["local_embedding", "error"]
    label(1173, 681, "Screening errors", AXIS, bold=True, anchor="middle")
    label(804, 714, "Brier tiebreak", bold=True)
    label(1001, 714, f"{chosen['brier']:.4f} vs {other['brier']:.4f}", bold=True)
    label(1410, 714, "61 features", bold=True, anchor="end")


def main():
    image_def()
    parts.append('<g font-family="Arial, sans-serif">')
    rect(0, 0, WIDTH, HEIGHT, "#FFFFFF")
    draw_masks()
    line(29, 285, 1410, 285, width=1.7)
    line(779, 306, 779, 704, width=1.7)
    draw_targets()
    study = json.loads(STUDY.read_text(encoding="utf-8"))
    records = {(row["features"], row["objective"]): row for row in study["internal_comparisons"]}
    draw_selection(records)
    parts.append("</g></svg>")
    svg = OUTPUT / "figure-02.svg"
    svg.write_text("\n".join(parts) + "\n", encoding="utf-8")
    for suffix, options in (("pdf", []), ("png", ["--export-width=3360"])):
        subprocess.run(
            [str(INKSCAPE), str(svg), f"--export-type={suffix}", *options,
             f"--export-filename={svg.with_suffix('.' + suffix)}"],
            check=True,
        )


if __name__ == "__main__":
    main()
