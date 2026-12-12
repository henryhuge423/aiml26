"""Render Figure S2 from the frozen multiview acquisition evaluations."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / "runs" / "multiview_acquisition_20261202"
OUTPUT = HERE / "figure-s2"
WIDTH_MM, HEIGHT_MM = 170, 140

INK = "#101828"
GRID = "#DDE4EF"
AXIS = "#8291AA"
MISS = "#F18C69"
FALSE_POS = "#5DCFC3"
DOMAIN_COLORS = ("#1459D1", "#8249D5")
DOMAINS = {"cofe_partial": "CoFe", "arcnet_partial": "CoFe + haze"}
POLICIES = {
    "newest_detail": "Current view",
    "mean_detail": "Mean probability",
    "memory_detail": "Evidence fusion",
}


def load_records():
    with (RUN / "evaluation-summary.json").open(encoding="utf-8") as source:
        evaluation = json.load(source)
    with (RUN / "cost_sensitive" / "summary.json").open(encoding="utf-8") as source:
        cost = json.load(source)
    assert evaluation["evaluation_images"] == 6217
    assert evaluation["primary_budget"] == 0.6
    assert evaluation["threshold"] == 0.5
    assert set(evaluation["domains"]) == set(DOMAINS)
    models = {
        (row["domain"], row["policy"]): row
        for row in evaluation["records"]
        if row["budget"] == 0.6 and row["policy"] in POLICIES
    }
    costs = {
        (row["domain"], row["miss_weight"]): row
        for row in cost["records"]
        if row["budget"] == 0.6 and row["policy"].startswith("memory_cost")
    }
    effects = {
        row["domain"]: row
        for row in evaluation["paired_primary_budget"]
        if (row["source"], row["candidate"], row["control"])
        == ("ALL", "memory_detail", "newest_detail")
    }
    assert len(models) == len(costs) == 6
    assert set(effects) == set(DOMAINS)
    for row in [*models.values(), *costs.values()]:
        assert (row["images"], row["retakes"]) == (6217, 3735)
        assert row["fn"] + row["fp"] == row["errors"]
    for domain, effect in effects.items():
        assert effect["errors_delta"] == (
            models[domain, "memory_detail"]["errors"] - models[domain, "newest_detail"]["errors"]
        )
        assert effect["interval_95"][0] < 0 < effect["interval_95"][1]
    return models, costs, effects


def style_axis(axis, grid, *, show_left=True):
    axis.set_axisbelow(True)
    axis.grid(axis=grid, color=GRID, linewidth=0.85)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines["left"].set_visible(show_left)
    axis.spines[["bottom", "left"]].set_color(AXIS)
    axis.tick_params(length=4, width=0.8, color=AXIS, labelcolor=INK, pad=4)


def panel_heading(figure, label, title, x, y):
    figure.text(x, y, label, fontsize=12, weight="bold", va="center")
    figure.text(x + 0.032, y, title, fontsize=10.5, weight="bold", va="center")


def draw_model_comparison(figure, models):
    panel_heading(figure, "a", "Same capture order", 0.024, 0.970)
    figure.legend(
        handles=[Patch(color=MISS, label="Misses"), Patch(color=FALSE_POS, label="False positives")],
        loc="center right", bbox_to_anchor=(0.973, 0.970), frameon=False, ncols=2,
        columnspacing=1.25, handlelength=1.1, handletextpad=0.48, borderaxespad=0, fontsize=8.5,
    )
    for index, (domain, name) in enumerate(DOMAINS.items()):
        left = [0.181, 0.594][index]
        figure.text(left, 0.914, name, fontsize=9.5, weight="bold", va="center")
        axis = figure.add_axes([left, 0.713, 0.378, 0.175])
        style_axis(axis, "x", show_left=False)
        axis.set_xlim(0, 2110)
        axis.set_ylim(-0.55, 2.55)
        axis.set_xticks([0, 500, 1000, 1500, 2000])
        axis.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        axis.set_yticks([2, 1, 0], POLICIES.values() if index == 0 else [""] * 3)
        axis.tick_params(axis="y", length=0, pad=6)
        if index == 0:
            axis.get_yticklabels()[-1].set_fontweight("bold")
        for y, policy in zip([2, 1, 0], POLICIES):
            row = models[domain, policy]
            misses, false_pos, total = row["fn"], row["fp"], row["errors"]
            axis.barh(y, misses, height=0.73, color=MISS)
            axis.barh(y, false_pos, height=0.73, left=misses, color=FALSE_POS)
            axis.text(misses / 2, y, f"{misses:,}", ha="center", va="center", fontsize=8.5)
            axis.text(misses + false_pos / 2, y, f"{false_pos:,}", ha="center", va="center", fontsize=8.5)
            axis.text(total + 39, y, f"{total:,}", va="center", weight="bold", fontsize=8.5)
    figure.text(0.573, 0.647, "Screening errors", ha="center", fontsize=9, va="center")


def draw_fusion_effect(figure, effects):
    panel_heading(figure, "b", "Fusion vs current", 0.024, 0.597)
    figure.text(0.972, 0.597, "Paired 95% CI", ha="right", va="center", fontsize=8.5)
    axis = figure.add_axes([0.181, 0.425, 0.586, 0.144])
    style_axis(axis, "x", show_left=False)
    axis.axvline(0, color=AXIS, linewidth=1.3)
    axis.set_xlim(-0.52, 0.73)
    axis.set_ylim(0, 2.55)
    axis.set_xticks([-0.5, -0.25, 0, 0.25, 0.5], ["−0.50", "−0.25", "0", "+0.25", "+0.50"])
    axis.set_yticks([])
    for y, color, (domain, name) in zip([1.90, 0.68], DOMAIN_COLORS, DOMAINS.items()):
        effect = effects[domain]
        low, high = (100 * bound for bound in effect["interval_95"])
        difference = 100 * effect["error_rate_delta"]
        axis.hlines(y, low, high, color=color, linewidth=2.2, zorder=3)
        axis.vlines([low, high], y - 0.105, y + 0.105, color=color, linewidth=1.3, zorder=3)
        axis.plot(difference, y, "D", color=color, markersize=5, zorder=4)
        axis.text(-0.035, y, name, ha="right", va="center", fontsize=8.5, weight="bold",
                  transform=axis.get_yaxis_transform())
        count = f"{effect['errors_delta']:+}".replace("-", "−")
        axis.text(1.04, y, f"{count} errors", va="center", fontsize=8.5, transform=axis.get_yaxis_transform())
    figure.text(0.474, 0.368, "Error-rate difference (pp)", ha="center", va="center", fontsize=9)


def draw_miss_cost(figure, costs):
    panel_heading(figure, "c", "Cost of missed cases", 0.024, 0.312)
    for i, (domain, name) in enumerate(DOMAINS.items()):
        left = [0.103, 0.567][i]
        figure.text(left, 0.267, name, fontsize=9.5, weight="bold", va="center")
        axis = figure.add_axes([left, 0.085, 0.405, 0.155])
        style_axis(axis, "both")
        axis.set_xlim(775, 895)
        axis.set_xticks([780, 805, 830, 855, 880])
        lower = [510, 870][i]
        axis.set_ylim(lower, lower + 75)
        axis.set_yticks([lower + offset for offset in [10, 30, 50, 70]])
        rows = [costs[domain, weight] for weight in [1, 2, 4]]
        xs = [row["fp"] for row in rows]
        ys = [row["fn"] for row in rows]
        color = DOMAIN_COLORS[i]
        axis.plot(xs, ys, color=color, linewidth=2.2, zorder=2)
        offsets = [(7, 6), (-7, -7), (-7, 0)]
        alignments = ["left", "right", "right"]
        for row, offset, alignment, mark in zip(rows, offsets, alignments, ["o", "s", "D"]):
            fp, fn = row["fp"], row["fn"]
            axis.plot(fp, fn, marker=mark, color=color, markersize=5.8, zorder=3)
            axis.annotate(
                f"{row['miss_weight']}×  ({fp}, {fn})", (fp, fn),
                xytext=offset, textcoords="offset points", ha=alignment, va="center",
                color=INK, weight="bold", fontsize=8.5,
            )
    figure.text(0.027, 0.155, "Missed glaucoma", rotation=90, ha="center", va="center", fontsize=9)
    figure.text(0.537, 0.027, "False positives", ha="center", fontsize=9, va="center")


def render():
    models, costs, effects = load_records()
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK,
        "axes.labelcolor": INK, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
        "figure.facecolor": "white", "savefig.facecolor": "white", "svg.fonttype": "none",
        "svg.hashsalt": "eye-sentinel-figure-s2", "pdf.fonttype": 42,
    })
    figure = plt.figure(figsize=(WIDTH_MM / 25.4, HEIGHT_MM / 25.4))
    for y in (0.622, 0.343):
        figure.add_artist(Line2D([0.024, 0.974], [y, y], lw=0.75, color=GRID))
    draw_model_comparison(figure, models)
    draw_fusion_effect(figure, effects)
    draw_miss_cost(figure, costs)
    for suffix in [".svg", ".png", ".pdf"]:
        figure.savefig(OUTPUT.with_suffix(suffix), dpi=300)
    plt.close(figure)


if __name__ == "__main__":
    render()
