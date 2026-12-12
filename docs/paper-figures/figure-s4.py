"""Render the saved specialist-review simulation on a four-panel layout."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter


HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "runs/robust_certifiable_20261202/human-review-triage-summary.json"
OUTPUT = HERE / "figure-s4"
INK = "#101828"
GRID = "#CED8E5"
WARM = "#C44B0B"
COOL = "#1459D1"
PURPLE = "#7920B4"
PALE = "#F0F5FF"
WIDTH_MM, HEIGHT_MM = 170, 119

COHORTS = (
    ("clean_disease_6965", "Clean", 3042, 3923, 697),
    ("cofe_no_mirror_5213", "CoFe", 2394, 2819, 522),
    ("arcnet_no_mirror_5213", "CoFe + haze", 2394, 2819, 522),
)
RULES = (
    ("no_review", "No review", INK, "o", "white"),
    ("uncertainty", "Gray zone", WARM, "D", WARM),
    ("negative_priority", "Borderline negative", COOL, "s", COOL),
)


def load_results():
    data = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    assert round(data["tau95"], 6) == 0.735071
    assert data["realistic_grader"] == {"sensitivity": 0.85, "specificity": 0.95}
    records = {(r["cohort"], r["rule"], r["review_budget"]): r for r in data["records"]
               if r["thr_rule"] == "thr_95"}
    paired = {r["cohort"]: r for r in data["paired_10pct"] if r["thr_rule"] == "thr_95"
              and (r["candidate"], r["control"]) == ("negative_priority", "uncertainty")}
    outcomes = []
    for source, _, positives, negatives, capacity in COHORTS:
        cohort = []
        for name, *_ in RULES:
            baseline = name == "no_review"
            row = records[source, name, 0 if baseline else 0.1]
            assert row["threshold"] == data["tau95"]
            assert row["reviewed"] == (0 if baseline else capacity)
            sensitivity = 1 - row["realistic_remaining_fn"] / positives
            specificity = 1 - row["realistic_remaining_fp"] / negatives
            assert abs(sensitivity - row["realistic_sensitivity"]) < .0001
            assert abs(specificity - row["realistic_specificity"]) < .0001
            cohort.append((100 * sensitivity, 100 * specificity))
        outcomes.append(cohort)
    return outcomes, [paired[key] for key, *_ in COHORTS]


def marker(color, shape, fill, label):
    return Line2D([], [], linestyle="none", marker=shape, color=color, mfc=fill, mec=color,
                  mew=.9, ms=5.5, label=label)


def title(fig, x, y, panel, text):
    fig.text(x, y, panel, fontsize=12, fontweight="bold", va="baseline")
    fig.text(x + .035, y, text, fontsize=10.4, fontweight="bold", va="baseline")


def draw_review(ax):
    ax.set(xlim=(0, 10), ylim=(0, 4))
    ax.axis("off")
    threshold_x = 7.04
    ax.text(.1, 3.55, "10% review budget", fontsize=10.4, fontweight="bold", va="center")
    for i in range(10):
        ax.plot(5.55 + i * .42, 3.56, marker="s", ms=5.5, mew=.9,
                mec=COOL, mfc=COOL if i == 0 else "white")
    ax.plot([threshold_x, threshold_x], [.57, 2.89], color=INK, lw=.95,
            linestyle=(0, (3, 2)), zorder=2)
    ax.text(threshold_x, 3.04, "Cutoff 0.735", ha="center", fontsize=8.3, fontweight="bold")
    for name, color, m, y, emphasized in (
        ("Gray zone", WARM, "D", 2.26, (2, 3, 4, 5)),
        ("Borderline\nnegative", COOL, "s", 1.12, (0, 1, 2, 3)),
    ):
        ax.text(.12, y, name, ha="left", va="center", fontsize=9, fontweight="bold")
        ax.plot([3.4, 9.75], [y, y], color=GRID, lw=1.15, zorder=1)
        score_x = [4.75, 5.45, 6.07, 6.70, 7.38, 8.01, 8.63, 9.33]
        for i, x in enumerate(score_x):
            ax.plot(x, y, marker=m, ms=6, mec=color, mew=.95,
                    mfc=color if i in emphasized else "white", zorder=3)
    ax.text(3.39, .3, "Lower score", ha="left", va="center", fontsize=8.3)
    ax.text(9.76, .3, "Higher score", ha="right", va="center", fontsize=8.3)


def chart_axes(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, linewidth=.45)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, pad=5, labelsize=8.3)
    ax.tick_params(axis="x", color=INK, labelsize=8.3, length=3)
    ax.xaxis.label.set_size(8.8)


def draw_effect(ax, paired):
    chart_axes(ax)
    ax.set(xlim=(-3.95, .85), ylim=(-.57, 2.89), xticks=[-3, -2, -1, 0],
           yticks=[2, 1, 0], yticklabels=[name for _, name, *_ in COHORTS],
           xlabel="Rate change (percentage points)")
    ax.axvline(0, color=INK, lw=.85, linestyle=(0, (3, 2)), zorder=1)
    ax.axhspan(.56, 1.44, facecolor=PALE, zorder=0)
    for i, result in enumerate(paired):
        for suffix, col, shape, shift in (("fn", COOL, "s", .17), ("err", PURPLE, "D", -.17)):
            effect = result[f"{suffix}_pp"]
            lo, hi = result[f"{suffix}_ci95_pp"]
            ax.errorbar(effect, 2-i+shift, xerr=[[effect-lo], [hi-effect]], fmt=shape, ms=5,
                        color=col, lw=1.35, capsize=2, zorder=3)
    ax.legend(handles=[marker(COOL, "s", COOL, "Misses"),
                       marker(PURPLE, "D", PURPLE, "Total errors")],
              loc="upper left", bbox_to_anchor=(-.10, 1), ncols=2, frameon=False, fontsize=8.3,
              columnspacing=1, handletextpad=.35, borderaxespad=.05)


def draw_performance(ax, outcomes, metric):
    chart_axes(ax)
    if metric == 0:
        ax.set(xlim=(54, 101), xticks=[55, 65, 75, 85, 95])
    else:
        ax.set(xlim=(87.2, 98.4), xticks=[88, 90, 92, 94, 96, 98])
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.set(ylim=(-.78, 2.72), yticks=[2, 1, 0],
           yticklabels=[name for _, name, *_ in COHORTS])
    ax.axhspan(.50, 1.50, facecolor=PALE, zorder=0)
    for i, cohort in enumerate(outcomes):
        y = 2-i
        for j, (row, (_, _, color, shape, fill)) in enumerate(zip(cohort, RULES)):
            value, row_y = row[metric], y + .31 - j * .31
            ax.plot(value, row_y, marker=shape, ms=5.5, color=color, mfc=fill, mew=.9,
                    zorder=3)
            ax.annotate(f"{value:.1f}", (value, row_y), xytext=(5, 0), textcoords="offset points",
                        fontsize=8.3, va="center", fontweight="bold" if j == 2 else "normal")


def main():
    outcomes, paired = load_results()
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.labelcolor": INK,
        "ytick.labelcolor": INK,
        "legend.labelcolor": INK,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })
    fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4), facecolor="white")
    title(fig, .035, .94, "a", "Simulated review")
    title(fig, .544, .94, "b", "Borderline negative − gray zone")
    title(fig, .035, .464, "c", "Sensitivity")
    title(fig, .544, .464, "d", "Specificity")
    draw_review(fig.add_axes([.035, .542, .465, .362]))
    draw_effect(fig.add_axes([.665, .602, .298, .288]), paired)
    draw_performance(fig.add_axes([.151, .100, .346, .305]), outcomes, 0)
    draw_performance(fig.add_axes([.665, .100, .298, .305]), outcomes, 1)
    handles = [marker(color, shape, fill, label) for _, label, color, shape, fill in RULES]
    fig.legend(handles=handles, loc="center", bbox_to_anchor=(.529, .030), ncols=3, frameon=False,
               fontsize=8.3, handletextpad=.36, columnspacing=1.65)
    divider = Line2D([.522, .522], [.078, .975], transform=fig.transFigure, color=GRID, lw=.6)
    fig.add_artist(divider)
    for extension in ("svg", "png", "pdf"):
        fig.savefig(OUTPUT.with_suffix(f".{extension}"), dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
