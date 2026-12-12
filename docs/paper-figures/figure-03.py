"""Render the AIROGS-Light matched-budget results and diagnostic allocation."""

import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.offsetbox import AnnotationBbox, DrawingArea
from matplotlib.patches import Circle, Rectangle


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / "runs" / "task_capture_test_20261201"
OUTPUT = HERE / "figure-03"
INK = "#18212B"
SLATE = "#53606D"
RULE = "#D8E1EA"
PALE = "#F1F5F9"
BLUE = "#1459D1"
ORANGE = "#D14D16"
COLORS = {"detail_value": ORANGE, "screening_value": BLUE, "defect_type": SLATE}
TINTS = {"detail_value": "#F0B495", "screening_value": "#A8C6FC"}
WIDTH = 170 * 72 / 25.4
HEIGHT = 520
HEIGHT_PT = 484


def load_run():
    summary = json.loads((RUN / "evaluation-summary.json").read_text(encoding="utf-8"))
    with (RUN / "selected-decisions.csv").open(encoding="utf-8", newline="") as source:
        decisions = [row for row in csv.DictReader(source) if row["sequential"] == "True"]
    records = {
        (row["method"], row["sequential"], row["budget_per_image"]): row
        for row in summary["records"]
    }
    assert len(decisions) == summary["images"] == 770
    assert summary["positives"] == 385
    assert all(row["fn"] + row["fp"] == row["errors"] for row in records.values())
    assert {row["retakes"] for (*_, budget), row in records.items() if budget == 0.6} == {462}
    for row in decisions:
        assert int(row["state"]).bit_count() == int(row["retakes"])
    assert sum(int(row["retakes"]) for row in decisions) == 462
    return summary, records, decisions


def write(fig, x, y, label, **kwargs):
    fig.text(x / WIDTH, y / HEIGHT, label, **kwargs)


def axes(fig, x, y, width, height):
    return fig.add_axes([x / WIDTH, y / HEIGHT, width / WIDTH, height / HEIGHT])


def line(fig, x1, x2, y, **kwargs):
    fig.add_artist(Line2D([x1 / WIDTH, x2 / WIDTH], [y / HEIGHT] * 2, **kwargs))


def title(fig, letter, heading, x, y):
    write(fig, x, y, letter, weight="bold", size=12)
    write(fig, x + 15, y, heading, weight="bold", size=10.5)


def axis(ax, grid):
    ax.set_axisbelow(True)
    ax.grid(axis=grid, color=RULE, linewidth=.65)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(SLATE)
    ax.tick_params(length=3, width=.65, color=SLATE, labelcolor=INK, pad=3, labelsize=8.5)


def signed(number):
    return f"{number:+d}".replace("-", "−")


def paired_results(fig, summary, records):
    ax = axes(fig, 65, 380, 165, 86)
    axis(ax, "x")
    group_y = [3.35, 2.62, 1.49, .76]
    policies = [("detail_value", False), ("screening_value", False),
                ("detail_value", True), ("screening_value", True)]
    for y, (policy, sequential) in zip(group_y, policies):
        row = records[policy, sequential, .6]
        fn, fp = row["fn"], row["fp"]
        ax.barh(y, fn, height=.55, color=COLORS[policy], zorder=3)
        ax.barh(y, fp, left=fn, height=.55, color=TINTS[policy], zorder=3)
        ax.text(fn / 2, y, str(fn), ha="center", va="center", color="white", weight="bold", size=8.8)
        ax.text(fn + fp / 2, y, str(fp), ha="center", va="center", weight="bold", size=8.6)
        ax.text(row["errors"] + 4, y, str(row["errors"]), va="center", weight="bold", size=9)
    ax.text(-7, 3, "Single", ha="right", va="center", weight="bold", size=8.8)
    ax.text(-7, 1.13, "Sequential", ha="right", va="center", weight="bold", size=8.8)
    ax.set(xlim=(0, 174), ylim=(.25, 3.85), xlabel="Screening errors")
    ax.set_yticks([])
    ax.set_xticks([0, 40, 80, 120, 160])
    for x, color, label in ((12, SLATE, "Misses"), (62, "#C5CED8", "False positives")):
        line(fig, x, x + 7, 340, lw=5, color=color, solid_capstyle="butt")
        write(fig, x + 10, 337, label, size=8.4)
    write(fig, 12, 320, "Diagnostic − detail, paired 95% CI", weight="bold", size=8.8)
    interval = axes(fig, 73, 287, 69, 27)
    interval.set(xlim=(-56, 1), ylim=(-.4, 1.4))
    interval.axvline(0, color=RULE, lw=1)
    interval.set_axis_off()
    for y, key in [(1, "single"), (0, "sequential")]:
        result = summary["selected_minus_detail"][key]
        low, high = map(int, result["paired_95pct"])
        effect = result["error_count_difference"]
        write(fig, 12, 306 if y else 291, key.title(), size=8.5)
        interval.hlines(y, low, high, color=BLUE, lw=1.4)
        interval.plot(effect, y, "o", color=BLUE, ms=4.4)
        write(fig, 149, 306 if y else 291, f"{signed(effect)}  [{signed(low)}, {signed(high)}]",
              size=8.5, weight="bold")


def budget_curve(fig, summary, records):
    ax = axes(fig, 291, 380, 176, 87)
    axis(ax, "y")
    budgets = sorted(b for method, sequential, b in records if method == "screening_value" and sequential)
    first = summary["first_capture"]["errors"]
    clean = summary["processed_reference"]["errors"]
    ax.axvline(.6, color="#CEDCF6", lw=1.2, zorder=0)
    for method, shape, style in [("defect_type", "D", (0, (3, 3))), ("detail_value", "s", "-"),
                                 ("screening_value", "o", "-")]:
        ys = [records[method, True, b]["errors"] for b in budgets]
        ax.plot([0]+budgets, [first]+ys, color=COLORS[method], marker=shape, ms=4.5, lw=1.7,
                linestyle=style, markevery=list(range(1, len(budgets)+1)), zorder=3)
    ax.scatter(0, first, s=24, color=INK, zorder=4)
    ax.annotate(f"First capture {first}", (0, first), xytext=(7, 5), textcoords="offset points", size=8.5)
    ax.axhline(clean, color=SLATE, ls=(0, (4, 3)), lw=.9, zorder=1)
    ax.text(.105, clean - 4, f"Clean reference {clean}", size=8.5, va="top")
    ax.set(xlim=(-.06, 1.88), ylim=(42, 245), xlabel="Retakes per photograph",
           ylabel="Screening errors")
    ax.set_xticks([0]+budgets, ["0"]+[f"{b:g}" for b in budgets])
    ax.set_yticks([80, 120, 160, 200])
    deltas = axes(fig, 291, 301, 176, 25)
    deltas.set(xlim=ax.get_xlim(), ylim=(0, 1))
    deltas.set_axis_off()
    write(fig, 247, 328, "Diagnostic − detail", size=8.8, weight="bold")
    for b in budgets:
        diff = records["screening_value", True, b]["errors"] - records["detail_value", True, b]["errors"]
        deltas.text(b, .5, signed(diff), ha="center", va="center", weight="bold", size=8.6)


def camera_icon(ax, xy, action, color):
    icon = DrawingArea(18, 18, clip=False)
    segments = []
    if action == "refocus":
        for x, y, sx, sy in [(2, 2, 1, 1), (16, 2, -1, 1), (2, 16, 1, -1), (16, 16, -1, -1)]:
            segments.append(([x+4*sx, x, x], [y, y, y+4*sy]))
        icon.add_artist(Circle((9, 9), 3.3, fc="none", ec=color, lw=1.3))
    elif action == "exposure":
        icon.add_artist(Circle((9, 9), 3.6, fc="none", ec=color, lw=1.3))
        for dx, dy in [(1, 0), (0, 1), (-1, 0), (0, -1), (.71, .71), (.71, -.71), (-.71, .71), (-.71, -.71)]:
            segments.append(([9+5.5*dx, 9+8*dx], [9+5.5*dy, 9+8*dy]))
    else:
        icon.add_artist(Rectangle((1.8, 3.8), 14.4, 10.4, fc="none", ec=color, lw=1.3))
        icon.add_artist(Rectangle((5.7, 6.5), 6.5, 4.8, fc="none", ec=color, lw=1.2, ls="--"))
    for xs, ys in segments:
        icon.add_artist(Line2D(xs, ys, color=color, lw=1.3, solid_capstyle="round"))
    ax.add_artist(AnnotationBbox(icon, xy, xycoords="data", frameon=False, pad=0, box_alignment=(.5, .5)))


def allocation(fig, records, decisions):
    histogram = Counter(int(r["retakes"]) for r in decisions)
    diagnostic = records["screening_value", True, .6]
    detail = records["detail_value", True, .6]
    ax = axes(fig, 53, 180, 177, 66)
    axis(ax, "y")
    for n in range(4):
        ax.bar(n, histogram[n], width=.54, color=BLUE if n else "#9CAABB", zorder=3)
        ax.text(n, histogram[n]+15, f"{histogram[n]}", ha="center", size=9.3, weight="bold")
    ax.set(xlim=(-.48, 3.46), ylim=(0, 475), xlabel="Retakes per photograph", ylabel="Photographs")
    ax.set_xticks(range(4))
    ax.set_yticks([0, 200, 400])
    write(fig, 12, 138, "Photos retaken", size=8.8)
    for x, method, shape, row in [(99, "screening_value", "o", diagnostic),
                                  (139, "detail_value", "s", detail)]:
        line(fig, x, x, 142, color=COLORS[method], marker=shape, markersize=4.8, linestyle="none", markevery=[0])
        write(fig, x + 7, 138, str(row["touched_images"]), size=9.4, weight="bold")

    actions = [("Exposure", "exposure", 1), ("Framing", "framing", 2), ("Refocus", "refocus", 0)]
    ax = axes(fig, 252, 157, 213, 88)
    ax.set(xlim=(0, 236), ylim=(-.56, 2.65))
    ax.set_axis_off()
    write(fig, 259, 250, "Diagnostic retake actions", size=9.3, weight="bold")
    for y, (name, icon, bit) in zip([2, 1, 0], actions):
        count = sum(bool(int(row["state"]) & (1 << bit)) for row in decisions)
        camera_icon(ax, (13, y+.16), icon, SLATE)
        ax.text(36, y+.33, name, size=8.8, va="center")
        ax.text(222, y+.33, f"{count}", color=INK, size=9.3, va="center", ha="right", weight="bold")
        ax.barh(y-.12, 185, left=36, height=.16, color=PALE)
        ax.barh(y-.12, 185*count/462, left=36, height=.16, color=BLUE)
    positive_actions = sum(int(r["retakes"]) for r in decisions if r["label"] == "1")
    write(fig, 259, 138, f"{positive_actions} of 462 retakes in referable eyes", weight="bold", size=8.9)


def tradeoff(fig, summary, records, decisions):
    task = records["screening_value", True, .6]
    detail = records["detail_value", True, .6]
    write(fig, 259, 105, f"{signed(task['fn']-detail['fn'])} misses, {signed(task['fp']-detail['fp'])} false positives", weight="bold", size=9.2)
    ax = axes(fig, 52, 32, 178, 68)
    axis(ax, "y")
    ax.plot([task["mean_detail"]*100, detail["mean_detail"]*100], [task["errors"], detail["errors"]],
            color="#A7B4C4", lw=1, zorder=2)
    for row, color, marker, offset, ha in [
        (task, BLUE, "o", (7, -2), "left"), (detail, ORANGE, "s", (-5, 5), "right")
    ]:
        point = (row["mean_detail"]*100, row["errors"])
        ax.scatter(*point, s=55, color=color, marker=marker, zorder=4)
        ax.annotate(f"{point[0]:.1f} / {point[1]}", point, xytext=offset,
                    textcoords="offset points", size=8.9, weight="bold", ha=ha)
    ax.set(xlim=(73, 84), ylim=(98, 156), xlabel="Local SSIM (points)", ylabel="Screening errors")
    ax.set_xticks([74, 76, 78, 80, 82, 84])
    ax.set_yticks([100, 120, 140])

    metric = axes(fig, 259, 31, 210, 36)
    metric.set(xlim=(.20, .55), ylim=(0, 1))
    metric.set_axis_off()
    write(fig, 259, 74, "Median distance from cutoff", size=9.1, weight="bold")
    threshold = summary["threshold"]
    distances = {
        taken: median(abs(float(row["first_score"])-threshold) for row in decisions
                      if (int(row["retakes"])>0) == taken)
        for taken in [True, False]
    }
    metric.hlines(.55, .23, .54, color=RULE, lw=3.2)
    for taken, color, name in [(True, BLUE, "Retaken"), (False, SLATE, "Unretaken")]:
        value = distances[taken]
        metric.scatter([value], [.55], color=color, s=30, zorder=3)
        metric.text(value, .13, f"{name} {value:.3f}", ha="center", va="top", size=8.8)


def make_figure(summary, records, decisions):
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "text.color": INK,
        "axes.labelcolor": INK,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none",
        "svg.hashsalt": "eye-sentinel-figure-03",
        "pdf.fonttype": 42,
    })
    fig = plt.figure(figsize=(WIDTH / 72, HEIGHT_PT / 72))
    for x, policy, marker, style, label in [
        (12, "screening_value", "o", "-", "Diagnostic prioritization"),
        (174, "detail_value", "s", "-", "Image detail prioritization"),
        (343, "defect_type", "D", "--", "Defect matching"),
    ]:
        line(fig, x, x + 10, 504, color=COLORS[policy], marker=marker, linestyle=style,
             markevery=[0], ms=4.5, lw=1.35)
        write(fig, x + 15, 501, label, size=8.8)
    for y in (492, 282, 129):
        line(fig, 12, 467, y, lw=.7, color=RULE)
    title(fig, "a", "462 retakes per policy", 12, 478)
    title(fig, "b", "Sequential budget response", 246, 478)
    title(fig, "c", "Where retakes went", 12, 266)
    title(fig, "d", "Structural fidelity and screening", 12, 113)
    paired_results(fig, summary, records)
    budget_curve(fig, summary, records)
    allocation(fig, records, decisions)
    tradeoff(fig, summary, records, decisions)
    return fig


def main():
    fig = make_figure(*load_run())
    fig.savefig(OUTPUT.with_suffix(".svg"), metadata={"Date": None, "Title": "AIROGS-Light screening results"})
    fig.savefig(OUTPUT.with_suffix(".pdf"), metadata={"CreationDate": None, "Title": "AIROGS-Light screening results"})
    fig.savefig(OUTPUT.with_suffix(".png"), dpi=360)
    plt.close(fig)


if __name__ == "__main__":
    main()
