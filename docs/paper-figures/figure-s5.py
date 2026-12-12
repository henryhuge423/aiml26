"""Render the policy cohorts and source composition from frozen run outputs."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Rectangle


FOLDER = Path(__file__).resolve().parent
FIGURE_MM = (170, 123)
RUNS = FOLDER.parents[1] / "runs"
PARTIAL = RUNS / "publication_acquisition_20261201"
LOCAL = RUNS / "task_capture_20261201"
RESERVED = RUNS / "task_capture_test_20261201"

INK = "#101828"
LINE = "#C4D1E3"
BLUE = "#1459D1"
TEAL = "#079E99"
SKY = "#56BDDA"
PLUM = "#773EC6"
ORANGE = "#D14D16"
PALE_BLUE = "#EEF4FF"
PALE_VIOLET = "#F3EEFF"
PALE_TEAL = "#E7F8F7"
PALE_ORANGE = "#FFF1E8"
MIRROR = "glaucoma_third_party_mirror"
TOTAL_COLUMN = 1370
SOURCE_NAMES = {
    "DATASET_101/ACRIMA": "ACRIMA",
    "DATASET_101/ODIR-5K": "ODIR-5K",
    "Kaggle-Eye_diseases_classification": "Kaggle Eye Diseases",
    "airogs-light-v2": "AIROGS-Light",
    "beh": "BEH",
    "crfo": "CRFO",
    "fives": "FIVES",
    "fundus_avseg": "Fundus-AVSeg",
    MIRROR: "G1020 mirror",
    "grape": "GRAPE",
    "hrf": "HRF",
    "hygd-1.1.0": "HYGD",
    "keh": "KEH",
    "lag_part1": "LAG (part 1)",
    "les_av": "LES-AV",
    "mshf": "MSHF",
    "papila": "PAPILA",
    "rim_one_dl": "RIM-ONE DL",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def size(row):
    return row["positive"] + row["negative"]


def box(ax, x, y, w, h, fill):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, facecolor=fill, edgecolor="none",
        boxstyle="round,pad=0,rounding_size=0.015",
    ))


def label(ax, x, y, value, *, fs=8.3, bold=False, ha="left"):
    ax.text(x, y, value, va="center", ha=ha, fontsize=fs,
            fontweight="bold" if bold else "normal", color=INK)


def split_bar(ax, x, y, w, h, first, second, colors):
    first_width = w * first / (first + second)
    ax.add_patch(Rectangle((x, y), first_width, h, facecolor=colors[0], edgecolor="none"))
    ax.add_patch(Rectangle((x + first_width, y), w - first_width, h,
                           facecolor=colors[1], edgecolor="none"))
    ax.plot([x + first_width, x + first_width], [y, y + h], c="white", lw=1.3)


def draw_grouping(ax):
    label(ax, 0.0, 0.971, "Group before splitting", fs=9.7, bold=True)
    entries = ((0.000, PALE_BLUE, BLUE, "Patient / eye"),
               (0.341, PALE_VIOLET, PLUM, "Duplicates"),
               (0.682, PALE_TEAL, TEAL, "Simulation"))
    for x, pale, color, name in entries:
        box(ax, x, 0.814, 0.318, 0.120, pale)
        label(ax, x + 0.159, 0.841, name, bold=True, ha="center")
        c, y = x + 0.159, 0.892
        if name == "Patient / eye":
            for dx in (-0.024, 0.024):
                ax.add_patch(Circle((c + dx, y + 0.010), 0.010, color=color))
            ax.add_patch(Arc((c, y - 0.006), 0.090, 0.039, theta1=18, theta2=162,
                             edgecolor=color, linewidth=2.0))
            ax.add_patch(Arc((c, y + 0.021), 0.090, 0.039, theta1=198, theta2=342,
                             edgecolor=color, linewidth=2.0))
        elif name == "Duplicates":
            for dx, dy in ((-0.029, 0.002), (-0.006, -0.009)):
                ax.add_patch(Rectangle((c + dx, y + dy), 0.038, 0.031,
                                       facecolor="white", edgecolor=color, linewidth=1.7))
            ax.plot([c + 0.002, c + 0.012, c + 0.024], [y + 0.001, y + 0.011, y + 0.001],
                    color=color, lw=1.5)
        else:
            ax.plot([c - 0.031, c, c + 0.031], [y + 0.018, y - 0.007, y + 0.018],
                    color=color, lw=1.7)
            for dx, dy in ((-0.031, 0.018), (0, -0.007), (0.031, 0.018)):
                ax.add_patch(Circle((c + dx, y + dy), 0.009, facecolor="white",
                                    edgecolor=color, linewidth=1.8))
    ax.add_patch(FancyArrowPatch((0.5, 0.808), (0.5, 0.777), arrowstyle="-|>",
                                 mutation_scale=14, linewidth=1.5, color=INK))


def draw_partition(ax, local, dev, heldout, selection, fit_n, fit_sources,
                   eval_total, eval_sources, n_groups, mirror_n):
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    draw_grouping(ax)
    label(ax, 0.0, 0.739, "AIROGS-Light", fs=9.7, bold=True)
    label(ax, 1.0, 0.739, "Fig. 3", ha="right")
    box(ax, 0.0, 0.579, 1.0, 0.126, PALE_VIOLET)
    local_fit = local["inner_training_images"]
    local_selection = local["internal_validation_images"]
    label(ax, 0.032, 0.674, f"{local['policy_training_images']:,}  Policy cohort", fs=9, bold=True)
    split_bar(ax, 0.032, 0.624, 0.936, 0.026, local_fit, local_selection, (PLUM, SKY))
    label(ax, 0.032, 0.600, f"{local_fit:,} Fit")
    label(ax, 0.968, 0.600, f"{local_selection:,} Select", ha="right")

    box(ax, 0.0, 0.413, 0.487, 0.144, PALE_BLUE)
    box(ax, 0.513, 0.413, 0.487, 0.144, PALE_TEAL)
    label(ax, 0.032, 0.515, f"{dev['images']:,}", fs=11, bold=True)
    label(ax, 0.032, 0.459, "Development")
    label(ax, 0.545, 0.520, f"{heldout['images']:,}  Reserved test", fs=8.7, bold=True)
    positive = heldout["positives"]
    negative = heldout["images"] - positive
    split_bar(ax, 0.545, 0.470, 0.423, 0.025, positive, negative, (BLUE, TEAL))
    label(ax, 0.545, 0.440, f"{positive:,} +")
    label(ax, 0.968, 0.440, f"{negative:,} −", ha="right")

    label(ax, 0.0, 0.363, "Cross-source replay", fs=9.7, bold=True)
    label(ax, 1.0, 0.363, "Fig. 4", ha="right")
    box(ax, 0.0, 0.134, 0.487, 0.195, PALE_VIOLET)
    box(ax, 0.513, 0.134, 0.487, 0.195, PALE_TEAL)
    label(ax, 0.032, 0.297, f"{fit_n:,} Policy cohort", fs=8.5, bold=True)
    label(ax, 0.032, 0.257, f"{fit_sources} sources")
    cross_fit = selection["internal_training_images"]
    cross_select = selection["internal_validation_images"]
    split_bar(ax, 0.032, 0.204, 0.423, 0.027, cross_fit, cross_select, (PLUM, SKY))
    label(ax, 0.032, 0.168, f"{cross_fit:,} Fit")
    label(ax, 0.455, 0.168, f"{cross_select:,} Select", ha="right")
    label(ax, 0.545, 0.297, f"{eval_total:,}  Evaluation", fs=8.7, bold=True)
    label(ax, 0.545, 0.258, f"{eval_sources} sources")
    label(ax, 0.545, 0.223, f"{n_groups:,} groups")
    keep = eval_total - mirror_n
    split_bar(ax, 0.545, 0.183, 0.423, 0.021, keep, mirror_n, (TEAL, ORANGE))
    label(ax, 0.545, 0.151, f"{keep:,} without mirror")

    ax.add_patch(Circle((0.023, 0.062), 0.022, facecolor=PALE_TEAL, edgecolor=TEAL, linewidth=1.5))
    ax.plot([0.013, 0.020, 0.035], [0.061, 0.053, 0.071], color=TEAL, lw=1.6,
            solid_capstyle="round")
    label(ax, 0.063, 0.062, "0 known group crossings", fs=9.4, bold=True)


def draw_source_composition(ax, rows):
    for y, row in enumerate(rows):
        is_mirror = row["source"] == MIRROR
        if is_mirror:
            ax.axhspan(y - 0.47, y + 0.47, color=PALE_ORANGE, zorder=0)
        ax.barh(y, row["positive"], height=0.67, color=BLUE, zorder=3)
        ax.barh(y, row["negative"], left=row["positive"], height=0.67, color=TEAL, zorder=3)
        ax.text(TOTAL_COLUMN, y, f"{size(row):,}", ha="right", va="center", color=INK, fontsize=8.3,
                fontweight="bold" if is_mirror else "normal")
    ax.text(TOTAL_COLUMN, -0.68, "Total", ha="right", va="bottom", fontsize=8.3, color=INK, fontweight="bold")
    ax.set_yticks(range(len(rows)), [SOURCE_NAMES[row["source"]] for row in rows])
    for tick, row in zip(ax.get_yticklabels(), rows):
        tick.set(color=INK, fontsize=8.3, fontweight="bold" if row["source"] == MIRROR else "normal")
    ax.set_xlim(0, TOTAL_COLUMN + 10)
    ax.set_ylim(len(rows) - 0.47, -0.51)
    ax.set_xticks(range(0, 1001, 250))
    ax.xaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    ax.tick_params(axis="x", color=LINE, labelcolor=INK, length=3, labelsize=8.3, pad=4)
    ax.tick_params(axis="y", length=0, pad=5)
    ax.set_xlabel("Evaluation photographs", color=INK, fontsize=9, labelpad=6)
    ax.xaxis.grid(color=LINE, linewidth=0.65)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(LINE)


def main():
    manifest = read_json(PARTIAL / "cohort-summary.json")
    eval_stats = read_json(PARTIAL / "evaluation-summary.json")
    selection = read_json(PARTIAL / "selection-summary.json")
    verification = read_json(PARTIAL / "verification.json")
    local = read_json(LOCAL / "training-summary.json")
    dev = read_json(LOCAL / "evaluation-summary.json")
    heldout = read_json(RESERVED / "evaluation-summary.json")
    local_audit = read_json(RESERVED / "verification.json")
    rows = sorted((row for row in manifest["counts"] if row["role"] == "evaluation"), key=size, reverse=True)
    mirror_n = next(size(row) for row in rows if row["source"] == MIRROR)
    eval_total = sum(size(row) for row in rows)
    n_positive = sum(row["positive"] for row in rows)
    n_groups = next(row["groups"] for row in eval_stats["paired_comparisons"] if row["source"] == "pooled")
    fit_n = manifest["role_counts"]["policy_train"]
    fit_sources = sum(row["role"] == "policy_train" for row in manifest["counts"])
    with (RUNS / "multiview_acquisition_20261202" / "dataset-roles.csv").open(encoding="utf-8") as handle:
        dataset_eval_size = {row["source"]: int(row["acquisition_evaluation"]) for row in csv.DictReader(handle)}
    assert all(dataset_eval_size[row["source"]] == size(row) for row in rows)
    assert (len(rows), eval_total, n_positive, n_groups, mirror_n) == (18, 6217, 2689, 5339, 1004)
    assert verification["known_training_evaluation_group_overlap"] == 0
    assert local_audit["training_development_test_group_overlap"] == 0
    assert local["inner_training_images"] + local["internal_validation_images"] == local["policy_training_images"]
    assert selection["internal_training_images"] + selection["internal_validation_images"] == fit_n

    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK,
                         "svg.fonttype": "none", "pdf.fonttype": 42})
    fig = plt.figure(figsize=tuple(size_mm / 25.4 for size_mm in FIGURE_MM), facecolor="white")
    headings = [(0.031, "a", "Cohort partitioning"), (0.503, "b", "Cross-source composition")]
    for x, letter, title in headings:
        fig.text(x, 0.947, letter, fontsize=12, fontweight="bold", va="center")
        fig.text(x + 0.034, 0.947, title, fontsize=10.4, fontweight="bold", va="center")
    fig.add_artist(Line2D([0.487, 0.487], [0.084, 0.917], transform=fig.transFigure, c=LINE, lw=0.8))
    fig.text(0.503, 0.886, f"{eval_total:,} photos", fontsize=9, fontweight="bold", va="center")
    for x, n, name, color in ((0.664, n_positive, "positive", BLUE),
                               (0.823, eval_total - n_positive, "negative", TEAL)):
        fig.add_artist(Rectangle((x, 0.875), 0.015, 0.022, transform=fig.transFigure,
                                 facecolor=color, edgecolor="none"))
        fig.text(x + 0.022, 0.886, f"{n:,} {name}", fontsize=8.3, va="center")
    left = fig.add_axes([0.031, 0.050, 0.436, 0.851])
    right = fig.add_axes([0.685, 0.111, 0.285, 0.712])
    draw_partition(left, local, dev, heldout, selection, fit_n, fit_sources,
                   eval_total, len(rows), n_groups, mirror_n)
    draw_source_composition(right, rows)
    for extension in ("svg", "pdf", "png"):
        fig.savefig(FOLDER / f"figure-s5.{extension}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
