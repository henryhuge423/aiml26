"""Draw same-eye examples from original RGB archives and frozen model outputs."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, Rectangle
from PIL import Image


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
INK = "#18212B"
ORANGE = "#D14D16"
COBALT = "#1459D1"
RULE = "#CBD4DF"
RAIL = "#E7ECF2"
GOLD = "#FFE78C"
GOLD_DARK = "#9A6805"
PAPER = "#FFFFFF"
WIDTH, HEIGHT = 1400, 1006
PANEL = 648
PHOTO = 310
PHOTO_TOP = 278
ZOOM = 166
ZOOM_TOP = 618


def label(ax, x, y, value, size=26, *, bold=False, align="left"):
    ax.text(
        x, y, value, ha=align, va="baseline", color=INK, zorder=8,
        fontsize=size * (12 * 72 / WIDTH), fontweight="bold" if bold else "normal",
    )


def stroke(ax, x, y, *, color=RULE, width=1, style="-", layer=4, alpha=1):
    ax.plot(x, y, color=color, linewidth=width, linestyle=style,
            zorder=layer, alpha=alpha, solid_capstyle="round")


def add_icon(ax, x, y, action, color):
    if action in ("refocus", "obstruction"):
        for dx in (-1, 1):
            for dy in (-1, 1):
                stroke(ax, [x + 4 * dx, x + 11 * dx, x + 11 * dx],
                       [y + 10 * dy, y + 10 * dy, y + 4 * dy], color=color, width=1.05)
    if action == "obstruction":
        curve = [-7, -3, 0, 3, 7]
        for side in (-1, 1):
            stroke(ax, [x + step for step in curve],
                   [y + side * offset for offset in (0, 3, 4, 3, 0)], color=color, width=1)
        ax.add_patch(Circle((x, y), 2, facecolor=color, edgecolor="none", zorder=5))
    else:
        radius = 4.3 if action == "refocus" else 5.3
        ax.add_patch(Circle((x, y), radius, fill=False, edgecolor=color, linewidth=1.05, zorder=5))
    if action == "exposure":
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (.71, .71), (-.71, .71), (.71, -.71), (-.71, -.71)):
            stroke(ax, [x + dx * 8, x + dx * 11.5], [y + dy * 8, y + dy * 11.5],
                   color=color, width=1.05)


def action_row(ax, x, result):
    active = result["active_quality"]
    winner = active["recommended_action"]
    gains = active["action_gains"]
    assert winner == max(gains, key=gains.get)
    assert active["expected_gain"] == gains[winner]
    label(ax, x, 136, "Predicted local SSIM gain (points)", 25, bold=True)
    for offset, (action, name) in zip((15, 235, 455), (
        ("refocus", "Refocus"), ("exposure", "Exposure"), ("obstruction", "Reframe")
    )):
        mark = ORANGE if action == winner else INK
        add_icon(ax, x + offset, 170, action, mark)
        label(ax, x + offset + 25, 178, name, 25, bold=action == winner)
        gain = f"{100 * gains[action]:+.2f}".replace("-", "−")
        label(ax, x + offset + 25, 209, gain, 29, bold=action == winner)
    stroke(ax, [x, x + PANEL], [228, 228])


def image_artist(ax, image, x, y, width):
    ax.imshow(
        image, extent=(x, x + width, y + width, y), interpolation="lanczos",
        aspect="equal", zorder=1,
    )


def draw_photo(ax, image, roi, x, zoom_x):
    # The HRF horizontal margins are black. Preserve pixel aspect ratio and colour.
    side = min(image.size)
    margin_x, margin_y = (image.width - side) // 2, (image.height - side) // 2
    display_box = (margin_x, margin_y, margin_x + side, margin_y + side)
    x0, y0, x1, y1 = roi
    assert x1 - x0 == y1 - y0
    assert display_box[0] <= x0 < x1 <= display_box[2]
    assert display_box[1] <= y0 < y1 <= display_box[3]
    image_artist(ax, image.crop(display_box), x, PHOTO_TOP, PHOTO)
    image_artist(ax, image.crop(tuple(roi)), zoom_x, ZOOM_TOP, ZOOM)

    scale = PHOTO / side
    sx, sy = x + (x0 - margin_x) * scale, PHOTO_TOP + (y0 - margin_y) * scale
    size = (x1 - x0) * scale
    for color, width in ((INK, 2.4), (GOLD, 1.45)):
        ax.add_patch(Rectangle((sx, sy), size, size, linewidth=width,
                               fill=False, edgecolor=color, zorder=5))
    ax.add_patch(Rectangle((zoom_x, ZOOM_TOP), ZOOM, ZOOM, linewidth=1.35,
                           fill=False, edgecolor=GOLD, zorder=5))

    anchor_x = sx + size / 2
    destination = max(zoom_x + 15, min(anchor_x, zoom_x + ZOOM - 15))
    lower_edge = PHOTO_TOP + PHOTO
    stroke(ax, [anchor_x, anchor_x], [sy + size, lower_edge],
           color=GOLD, width=.75, style=(0, (2, 2)), alpha=.68, layer=3)
    stroke(ax, [anchor_x, anchor_x, destination], [lower_edge, lower_edge + 7, ZOOM_TOP],
           color=GOLD_DARK, width=.9)


def image_metrics(result, style):
    quality = result["active_quality"]
    if style == "sharpness":
        return (result["quality"]["local_sharpness"], quality["capture_quality_index"])
    inferior = next(part["score"] for part in quality["parts"] if part["key"] == "inferior")
    return (100 * inferior, 100 * quality["detail_index"])


def metric_pair(ax, x, y, name, values, precision):
    def format_value(value):
        return f"{value:.{precision}f}".replace("-", "−")

    center = x + PANEL / 2
    label(ax, center, y, name, 24, align="center")
    label(ax, center - 76, y + 34, format_value(values[0]), 29, bold=True, align="center")
    label(ax, center + 76, y + 34, format_value(values[1]), 29, bold=True, align="center")
    tip = center + 19
    stroke(ax, [center - 19, tip], [y + 25, y + 25], color=INK, width=1)
    stroke(ax, [tip - 6, tip, tip - 6], [y + 20, y + 25, y + 30], color=INK, width=1)


def score_comparison(ax, x, pair):
    low, high = (result["disease"] for result in pair)
    cutoff = low["threshold"]
    assert cutoff == high["threshold"] == 0.5991034507751465
    rail_start, rail_end = x + 193, x + 449
    cutoff_x = rail_start + (rail_end - rail_start) * cutoff
    stroke(ax, [x, x + PANEL], [806, 806])
    label(ax, x, 846, "Screening score", 30, bold=True)
    label(ax, cutoff_x, 878, f"Cutoff {cutoff:.3f}", 24, align="center")
    stroke(ax, [cutoff_x, cutoff_x], [885, 955], color=INK, width=.9, style=(0, (3, 3)))
    for y, grade, disease, marker in ((899, "Lower", low, "o"), (940, "Higher", high, "D")):
        predicted = disease["score"]
        positive = disease["positive"]
        assert positive == (predicted > cutoff)
        stroke(ax, [rail_start, rail_end], [y, y], color=RAIL, width=2.8, layer=2)
        ax.plot(rail_start + (rail_end - rail_start) * predicted, y, marker=marker,
                color=COBALT, markersize=6.2, markerfacecolor=COBALT if positive else PAPER,
                markeredgewidth=1.25, linestyle="none", zorder=5)
        label(ax, x, y + 8, grade, 24)
        score = "<0.001" if predicted < 0.001 else f"{predicted:.3f}"
        label(ax, x + 170, y + 8, score, 25, bold=True, align="right")
        call = "Screen-positive" if positive else "Screen-negative"
        label(ax, x + PANEL, y + 8, call, 24, bold=True, align="right")
    label(ax, rail_start, 979, "0", 24, align="center")
    label(ax, rail_end, 979, "1", 24, align="center")


def panel(ax, x, number, title, source_label, case, identities, style):
    label(ax, x, 52, number, 34, bold=True)
    label(ax, x + 43, 52, title, 30, bold=True)
    label(ax, x + 43, 87, source_label, 25)
    stroke(ax, [x, x + PANEL], [103, 103])
    pair = (case["first"], case["second"])
    action_row(ax, x, pair[0])
    for index, (result, grade, heading) in enumerate(zip(pair, ("low", "high"), ("Lower quality", "Higher quality"))):
        photo_x = x + index * (PANEL - PHOTO)
        zoom_x = x + 7 if index == 0 else x + PANEL - 7 - ZOOM
        label(ax, photo_x, 262, heading, 26, bold=True)
        identity = identities[case["source"], case["pair_id"], grade]
        source = ROOT / "data/review/capture-disc-20261130/images" / (identity + ".png")
        with Image.open(source) as rgb:
            draw_photo(ax, rgb.convert("RGB"), result["active_quality"]["disc_box"], photo_x, zoom_x)
    names = ("Local sharpness", "Pair preference") if style == "sharpness" else ("Inferior rim detail", "Overall disc detail")
    values = zip(*(image_metrics(result, style) for result in pair))
    for y, name, measures in zip((653, 738), names, values):
        metric_pair(ax, x, y, name, measures, 2 if style == "sharpness" else 1)
    score_comparison(ax, x, pair)


def main():
    plt.rcParams.update({
        "font.family": "Arial", "svg.fonttype": "none", "image.composite_image": False,
        "pdf.fonttype": 42,
    })
    raw = json.loads((ROOT / "runs/active_capture_20261201/website-data.json").read_text(encoding="utf-8"))
    cases = {(case["source"], case["pair_id"]): case for case in raw["cases"]}
    with (ROOT / "runs/capture_disc_20261130/coordinator-key.csv").open(
        encoding="utf-8-sig", newline=""
    ) as stream:
        ids = {
            (row["source"], row["pair_id"], row["reference_grade"]): row["image_id"]
            for row in csv.DictReader(stream)
        }
    fig = plt.figure(figsize=(12, 12 * HEIGHT / WIDTH), facecolor=PAPER)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0))
    ax.set_axis_off()
    panel(ax, 29, "a", "Same screening call", "Real Fundus · 00002",
          cases["Real Fundus", "00002"], ids, "sharpness")
    panel(ax, 723, "b", "Screening cutoff crossed", "HRF · pair 11",
          cases["HRF same-eye", "11"], ids, "detail")
    stroke(ax, [700, 700], [22, 979])
    for suffix in ("svg", "pdf", "png"):
        fig.savefig(OUT / f"figure-05.{suffix}", dpi=300, facecolor=PAPER)


if __name__ == "__main__":
    main()
