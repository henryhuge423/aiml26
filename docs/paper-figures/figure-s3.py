"""Render the first-capture and real-pair results of the robust-reader audit."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter, StrMethodFormatter


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "runs/robust_certifiable_20261202/five-benchmark-audit.json"
INK = "#101828"
GRID = "#D6E0ED"
NAMES = ("Robust-B0", "Clean-trained Stage 2", "Paired-degradation Stage 2")
ACCENTS = ("#1459D1", "#B35904", "#7920B9")
FILLS = ("#79ADFA", "#FDB565", "#CF96FA")
MARKERS = ("o", "s", "D")
THRESHOLD = "0.735071"
BENCHMARKS = (
    ("benchmark1_clean", "ALL", "Clean"),
    ("benchmark2_cofe_6217", "ALL_6217", "CoFe"),
    ("benchmark3_arcnet_6217", "ALL_6217", "CoFe + ArcNet"),
)
PAIR_COHORTS = (("HRF same-eye (18)", "HRF"), ("Real Fundus (120)", "Real Fundus"))
ROW_CENTERS = (8.4, 4.75, 1.1)
MM_PER_INCH = 25.4
WIDTH_MM, HEIGHT_MM = 170, 120


def load_data():
    audit = json.loads(SOURCE.read_text(encoding="utf-8"))
    readers = ("global_b0", "clean_adaptive", "robust_adaptive")
    captures = []
    for benchmark, stratum, name in BENCHMARKS:
        group = audit[benchmark]
        records = {r["model"]: r for r in group["records"]
                   if r["stratum"] == stratum and r["thr_rule"] == "thr_95"
                   and r.get("scope", "disease_evaluation") == "disease_evaluation"}
        comparisons = {r["control"]: r for r in group["paired"]
                       if r["stratum"] == stratum and r["thr_rule"] == "thr_95"
                       and r.get("scope", "disease_evaluation") == "disease_evaluation"
                       and r["candidate"] == readers[-1]}
        rows = [records[model] for model in readers]
        contrasts = [comparisons[model] for model in readers[:2]]
        assert all(row["fn"] + row["fp"] == row["errors"] for row in rows)
        assert all(f'{row["threshold"]:.6f}' == THRESHOLD for row in rows)
        assert all(pair["d_err"] == rows[2]["errors"] - control["errors"]
                   for pair, control in zip(contrasts, rows[:2]))
        captures.append((name, rows, contrasts))

    readers = ("global_b0", "clean_resglobal", "robust_resglobal")
    real_pairs = []
    for cohort, name in PAIR_COHORTS:
        lookup = {r["model"]: r for r in audit["benchmark4_real_pairs_138"]
                  if r["cohort"] == cohort}
        real_pairs.append((name, [lookup[model] for model in readers]))
    return captures, real_pairs


def panel(fig, letter, title, x, y):
    fig.text(x, y, letter, fontsize=12, weight="bold", va="center")
    fig.text(x + .034, y, title, fontsize=10.8, weight="bold", va="center")


def style_axis(ax, grid_axis):
    ax.set_axisbelow(True)
    ax.grid(axis=grid_axis, color=GRID, linewidth=.52)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color(INK)
    ax.tick_params(length=2.6, pad=4, width=.62, color=INK, labelcolor=INK)


def draw_first_capture(ax, captures):
    style_axis(ax, "x")
    ax.set(xlim=(0, 2180), ylim=(-.55, 10), xticks=(0, 500, 1000, 1500, 2000),
           xlabel="Screening errors")
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.set_yticks(ROW_CENTERS, [f'{name}\n{rows[0]["images"]:,} photos'
                              for name, rows, _ in captures])
    ax.tick_params(axis="y", length=0, pad=5)
    for center, (_, rows, _) in zip(ROW_CENTERS, captures):
        for index, (offset, row) in enumerate(zip((1, 0, -1), rows)):
            y = center + offset
            ax.barh(y, row["fn"], height=.72, color=FILLS[index],
                    edgecolor=ACCENTS[index], linewidth=.65)
            ax.barh(y, row["fp"], left=row["fn"], height=.72, color="white",
                    hatch="////", edgecolor=ACCENTS[index], linewidth=.65)
            ax.text(row["errors"] + 35, y, f'{row["errors"]:,}',
                    va="center", fontsize=8.4, weight="bold")
    for y in (2.925, 6.575):
        ax.axhline(y, color=GRID, lw=.52)


def draw_differences(ax, captures):
    style_axis(ax, "x")
    ax.set(xlim=(-4.75, 1.02), ylim=(-.55, 10), xticks=(-4, -3, -2, -1, 0, 1),
           xlabel="Error-rate difference (pp)")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.axvline(0, color=INK, lw=.78, linestyle=(0, (3, 3)))
    for y in (2.925, 6.575):
        ax.axhline(y, color=GRID, lw=.52)
    for center, (_, _, contrasts) in zip(ROW_CENTERS, captures):
        for index, (offset, pair) in enumerate(zip((.48, -.48), contrasts)):
            x, (lo, hi) = pair["err_pp"], pair["err_ci95_pp"]
            y = center + offset
            ax.errorbar(x, y, xerr=[[x - lo], [hi - x]], fmt=MARKERS[index],
                        color=ACCENTS[index], linewidth=1.3, capsize=3, capthick=.9,
                        markersize=5.6)
            ax.text(hi + .10, y, f'{x:.2f}'.replace("-", "−"),
                    va="center", fontsize=8.4, weight="bold",
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": .7})


def draw_pair_flips(ax, rows, *, show_y):
    style_axis(ax, "y")
    ax.set(xlim=(-.47, 1.47), ylim=(0, 47), yticks=(0, 10, 20, 30, 40))
    ax.set_xticks([0, 1], [f"Cutoff {THRESHOLD}", "Cutoff 0.50"])
    ax.tick_params(axis="x", length=0)
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    if show_y:
        ax.set_ylabel("Pairs with a flip")
    else:
        ax.tick_params(axis="y", labelleft=False)
    for center, metric in enumerate(("flips_95", "flips_05")):
        for index, (offset, row) in enumerate(zip((-.228, 0, .228), rows)):
            x = center + offset
            flips = row[metric]
            rate = 100 * flips / row["pairs"]
            ax.bar(x, rate, width=.18, color=FILLS[index],
                   edgecolor=ACCENTS[index], linewidth=.7, zorder=3)
            ax.scatter(x, rate, marker=MARKERS[index], s=23, facecolor=ACCENTS[index],
                       edgecolor="white", linewidth=.55, zorder=4)
            ax.text(x, rate + 2.0, str(flips), ha="center", va="bottom",
                    fontsize=8.5, weight="bold")


def render():
    captures, pairs = load_data()
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8.4, "text.color": INK,
        "axes.labelsize": 9.1, "axes.linewidth": .62,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "figure.facecolor": "white", "savefig.facecolor": "white",
        "svg.fonttype": "none", "svg.hashsalt": "eye-sentinel-figure-s3",
        "pdf.fonttype": 42, "hatch.linewidth": .54,
    })
    fig = plt.figure(figsize=(WIDTH_MM / MM_PER_INCH, HEIGHT_MM / MM_PER_INCH))
    models = [Line2D([], [], marker=shape, markersize=5.8, linestyle="none",
                     color=color, label=name)
              for shape, color, name in zip(MARKERS, ACCENTS, NAMES)]
    errors = [
        Patch(facecolor="#B8D1FF", edgecolor=INK, label="Misses"),
        Patch(facecolor="white", edgecolor=INK, hatch="////", label="False positives"),
    ]
    fig.legend(handles=models + errors, ncols=5, frameon=False, loc="upper center",
               bbox_to_anchor=(.50, .992), fontsize=8.4, handlelength=1.3,
               handletextpad=.42, columnspacing=1.1, borderaxespad=0)

    panel(fig, "a", "First-capture errors", .028, .909)
    panel(fig, "b", "Paired error-rate change", .609, .909)
    draw_first_capture(fig.add_axes([.164, .535, .408, .330]), captures)
    draw_differences(fig.add_axes([.618, .535, .350, .330]), captures)

    panel(fig, "c", "Real same-eye screening flips", .028, .390)
    for index, (name, rows) in enumerate(pairs):
        ax = fig.add_axes([(.11, .56)[index], .085, .397, .239])
        draw_pair_flips(ax, rows, show_y=index == 0)
        ax.set_title(f'{name}  ·  {rows[0]["pairs"]} pairs',
                     fontsize=9.4, weight="bold", pad=6)
    for extension in ("svg", "pdf", "png"):
        fig.savefig(HERE / f"figure-s3.{extension}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    render()
