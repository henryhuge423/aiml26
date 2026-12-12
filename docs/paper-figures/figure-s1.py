"""Render structural recovery and diagnostic stopping from the frozen replay summaries."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter


HERE = Path(__file__).resolve().parent
RUNS = HERE.parents[1] / "runs"
OUTPUT = HERE / "figure-s1"
WIDTH_MM, HEIGHT_MM = 170, 113
LABEL_PT, TICK_PT, VALUE_PT = 9.0, 8.2, 8.4
INK = "#101828"
GRID = "#DAE2EC"
ORANGE = "#D14D16"
BLUE = "#1459D1"
MISSES = "#8BB8FF"
FALSE_POSITIVES = "#FDA9D1"
FOCUS_FILL = "#EDF4FF"
BUDGET_FILL = "#FFF2E8"
POLICIES = {
    "quality_refocus": ("Quality refocus", "#A55E00", "o", "-"),
    "defect_type": ("Defect matching", "#087F5B", "^", "-"),
    "learned_gain": ("Detail gain", ORANGE, "s", "-"),
    "oracle": ("Oracle", "#8129BA", "D", (0, (3, 2))),
}


def load_results():
    detail = json.loads(
        (RUNS / "active_capture_20261201" / "equal-budget-summary.json").read_text(encoding="utf-8")
    )
    task = json.loads(
        (RUNS / "task_capture_20261201" / "evaluation-summary.json").read_text(encoding="utf-8")
    )
    by_budget = {}
    for row in detail["records"]:
        by_budget.setdefault(row["retakes"], {})[row["method"]] = row
    assert sorted(by_budget) == [371, 742, 1113]
    assert all(set(rows) == set(POLICIES) for rows in by_budget.values())
    assert all(row["scenarios"] == 1236 for rows in by_budget.values() for row in rows.values())
    assert task["images"] == 773
    first = {"retakes": 0, **task["first_capture"]}
    stopping = sorted(task["stopping"], key=lambda row: row["retakes"])
    assert all(row["fn"] + row["fp"] == row["errors"] for row in [first, *stopping])
    return by_budget, detail["learned_minus_defect"], first, stopping


def panel_title(fig, letter, heading, x, y):
    fig.text(x, y, letter, fontsize=12, fontweight="bold", va="center")
    fig.text(x + 0.032, y, heading, fontsize=10.2, fontweight="bold", va="center")


def style_axis(ax, grid):
    ax.set_axisbelow(True)
    ax.grid(axis=grid, color=GRID, linewidth=0.48)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK)
    ax.tick_params(length=2.3, width=0.6, color=INK, labelcolor=INK, pad=2.5, labelsize=TICK_PT)


def structural_curves(fig, by_budget):
    ax = fig.add_axes([0.089, 0.590, 0.378, 0.268])
    style_axis(ax, "y")
    baseline = by_budget[742]["defect_type"]
    baseline = 100 * (baseline["resulting_detail"] - baseline["mean_gain"])
    budgets = sorted(by_budget)
    ax.axvspan(706, 778, color=BUDGET_FILL, zorder=0)
    ax.plot(0, baseline, "o", mfc=INK, mec="white", mew=0.55, ms=4.0, zorder=6)
    legend_handles = []
    for method, (label, color, marker, linestyle) in POLICIES.items():
        is_oracle = method == "oracle"
        scores = [100 * by_budget[count][method]["resulting_detail"] for count in budgets]
        ax.plot(
            [0, *budgets], [baseline, *scores], color=color, label=label,
            ls=linestyle, linewidth=1.45, zorder=4 if is_oracle else 3,
        )
        ax.plot(
            budgets, scores, marker, mfc="none" if is_oracle else color, mec=color,
            mew=0.8, ms=4.8 if is_oracle else 4.0, zorder=5,
        )
        legend_handles.append(
            Line2D(
                [], [], color=color, ls=linestyle, lw=1.3, marker=marker,
                mfc="none" if is_oracle else color, mew=0.8, ms=4.0, label=label,
            )
        )
    fig.legend(
        handles=legend_handles, ncol=2, loc="center left", bbox_to_anchor=(0.082, 0.910),
        frameon=False, handlelength=1.4, columnspacing=1.1, handletextpad=0.45, fontsize=TICK_PT,
    )
    ax.set(
        xlim=(-45, 1160), ylim=(54, 90), xticks=[0, *budgets], yticks=[55, 65, 75, 85],
        xlabel="Simulated retakes", ylabel="Mean local SSIM (points)",
    )
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))


def structural_contrast(fig, by_budget, intervals):
    ax = fig.add_axes([0.089, 0.110, 0.378, 0.295])
    style_axis(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.yaxis.labelpad = 2
    ax.axvline(0, color=INK, linewidth=0.55)
    ax.axhspan(0.67, 1.33, color=BUDGET_FILL, zorder=0)
    for y, (budget, rows) in enumerate(sorted(by_budget.items(), reverse=True)):
        record = intervals[f"{rows['learned_gain']['fraction']:g}"]
        mean = 100 * record["mean"]
        low, high = [100 * value for value in record["paired_95pct"]]
        ax.errorbar(
            mean, y, xerr=[[mean-low], [high-mean]], fmt="s", color=ORANGE,
            lw=1.5, capsize=2.8, capthick=0.8, ms=5.4, mew=0.55, zorder=4,
        )
        ax.text(high + 0.33, y, f"+{mean:.2f}", va="center", fontsize=VALUE_PT, fontweight="bold")
    ax.set(
        xlim=(-0.3, 13.05), ylim=(-0.54, 2.54), xticks=[0, 3, 6, 9, 12],
        yticks=[2, 1, 0], yticklabels=[f"{budget:,}" for budget in sorted(by_budget)],
        ylabel="Simulated retakes", xlabel="Detail gain − defect matching (SSIM points)",
    )


def stopping_curve(fig, first, stopping):
    ax = fig.add_axes([0.581, 0.590, 0.385, 0.298])
    style_axis(ax, "y")
    ax.axvspan(713, 805, color=FOCUS_FILL, zorder=0)
    ax.plot(
        [row["retakes"] for row in stopping],
        [row["errors"] for row in stopping],
        color=BLUE, lw=1.5, zorder=3,
    )
    ax.plot(0, first["errors"], "D", mfc="white", mec=INK, mew=0.9, ms=4.5, zorder=4)
    ax.annotate(
        "First capture", (0, first["errors"]), xytext=(6.6, 0), textcoords="offset points",
        va="center", fontsize=TICK_PT,
    )
    offsets = {0.1: (5.5, 4.5), 0.05: (0, 8), 0.025: (0, -9.5), 0.01: (0, 8), 0: (0, 8)}
    for row in stopping:
        cost = row["cost"]
        x, y = row["retakes"], row["errors"]
        ax.plot(
            x, y, "o", mfc=BLUE if cost == 0.025 else "white",
            mec=BLUE, mew=1.0, ms=5.6 if cost == 0.025 else 4.6, zorder=4,
        )
        ox, oy = offsets[cost]
        ax.annotate(
            f"{cost:g}", (x, y), xytext=(ox, oy), textcoords="offset points",
            ha="left" if cost == 0.1 else "center", va="center",
            fontsize=VALUE_PT, fontweight="bold" if cost == 0.025 else "normal",
        )
    ax.set(
        xlim=(-64, 1760), ylim=(39, 238), xticks=[0, 400, 800, 1200, 1600],
        yticks=[50, 100, 150, 200], xlabel="Simulated retakes", ylabel="Screening errors",
    )
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))


def stopping_errors(fig, first, stopping):
    ax = fig.add_axes([0.581, 0.110, 0.385, 0.295])
    style_axis(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    rows = [first, *stopping]
    for y, row in enumerate(rows):
        selected = row.get("cost") == 0.025
        if selected:
            ax.axhspan(y-0.46, y+0.46, color=FOCUS_FILL, zorder=0)
        fn, fp = row["fn"], row["fp"]
        ax.barh(y, fn, height=0.71, color=MISSES, zorder=3)
        ax.barh(y, fp, left=fn, height=0.71, color=FALSE_POSITIVES, zorder=3)
        ax.text(fn/2, y, f"{fn}", ha="center", va="center", size=VALUE_PT, weight="bold")
        ax.text(fn + fp/2, y, f"{fp}", ha="center", va="center", size=VALUE_PT)
        ax.text(fn + fp + 4, y, f"{row['errors']}", va="center", size=VALUE_PT, weight="bold")
    ax.set(
        xlim=(0, 246), ylim=(5.55, -0.55), xticks=[0, 50, 100, 150, 200],
        xlabel="Screening errors", ylabel="Simulated retakes",
        yticks=range(len(rows)), yticklabels=[f"{row['retakes']:,}" for row in rows],
    )
    fig.legend(
        handles=[
            Patch(color=MISSES, label="Misses"),
            Patch(color=FALSE_POSITIVES, label="False positives"),
        ],
        ncol=2, loc="center left", bbox_to_anchor=(0.577, 0.435), frameon=False,
        handlelength=1.0, columnspacing=1.25, handletextpad=0.45, fontsize=TICK_PT,
    )


def draw_figure(by_budget, intervals, first, stopping):
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": TICK_PT,
        "text.color": INK,
        "legend.labelcolor": INK,
        "axes.labelcolor": INK,
        "axes.labelsize": LABEL_PT,
        "axes.linewidth": 0.6,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "svg.fonttype": "none",
        "svg.hashsalt": "eye-sentinel-figure-s1",
        "pdf.fonttype": 42,
    })
    fig = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4))
    panel_title(fig, "a", "Structural recovery", 0.023, 0.970)
    panel_title(fig, "c", "Gain over defect matching", 0.023, 0.479)
    panel_title(fig, "b", "Diagnostic stopping", 0.523, 0.970)
    panel_title(fig, "d", "Misses and false positives", 0.523, 0.479)
    structural_curves(fig, by_budget)
    structural_contrast(fig, by_budget, intervals)
    stopping_curve(fig, first, stopping)
    stopping_errors(fig, first, stopping)
    return fig


if __name__ == "__main__":
    figure = draw_figure(*load_results())
    figure.savefig(OUTPUT.with_suffix(".svg"), metadata={"Date": None})
    figure.savefig(OUTPUT.with_suffix(".pdf"), metadata={"CreationDate": None})
    figure.savefig(OUTPUT.with_suffix(".png"), dpi=300)
