"""Render Figure 4 from the frozen cross-source retake replay outputs."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, Patch
from matplotlib.ticker import FuncFormatter


HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / "runs" / "publication_acquisition_20261201"
OUTPUT = HERE / "figure-04"

INK, SLATE, RULE = "#18212B", "#435367", "#D7DFE9"
BLUE, RUST, PURPLE = "#1459D1", "#CC4810", "#6630B1"
BLUE_LIGHT, RUST_LIGHT, SLATE_LIGHT = "#AAC9FB", "#FFD0B5", "#DCE5EF"
MIRROR = "glaucoma_third_party_mirror"
POLICIES = {
    "first_capture": ("First capture", SLATE, SLATE_LIGHT),
    "detail_tree": ("Image detail\nprioritization", RUST, RUST_LIGHT),
    "task_tree": ("Immediate trees", BLUE, BLUE_LIGHT),
    "joint_one_step": ("Immediate net", BLUE, BLUE_LIGHT),
    "two_step": ("Two-step net", BLUE, BLUE_LIGHT),
}
DOMAINS = ("cofe_partial", "arcnet_partial")
SOURCE_LABELS = {
    "pooled": "Pooled",
    "DATASET_101/ACRIMA": "ACRIMA",
    "DATASET_101/ODIR-5K": "ODIR-5K",
    "airogs-light-v2": "AIROGS-Light",
    MIRROR: "G1020 mirror",
    "hygd-1.1.0": "HYGD",
    "keh": "KEH",
    "lag_part1": "LAG",
    "papila": "PAPILA",
    "rim_one_dl": "RIM-ONE DL",
}


def signed(value, decimals=0):
    return format(value, f"+,.{decimals}f").replace("-", "−")


def load_run():
    summary = json.loads((RUN / "evaluation-summary.json").read_text(encoding="utf-8"))
    pooled = {
        (row["domain"], row["policy"]): row
        for row in summary["pooled_metrics"]
        if row["budget_per_image"] == (0 if row["policy"] == "first_capture" else 0.6)
        and row["policy"] in POLICIES
    }
    paired = {
        (row["domain"], row["source"]): row
        for row in summary["paired_comparisons"]
        if row["candidate"] == "two_step" and row["control"] == "detail_tree"
    }
    with (RUN / "source-budget.csv").open(encoding="utf-8", newline="") as source:
        rows = [
            row
            for row in csv.DictReader(source)
            if row["domain"] == "cofe_partial" and row["budget_per_image"] == "0.6"
            and row["source"] != MIRROR and row["policy"] in ("detail_tree", "two_step")
        ]
    no_mirror = {
        policy: tuple(sum(int(row[col]) for row in rows if row["policy"] == policy)
                      for col in ("images", "errors"))
        for policy in ("detail_tree", "two_step")
    }
    assert {row["images"] for row in pooled.values()} == {6217}
    assert summary["sources"] == 18
    assert {row["captures"] for row in pooled.values() if row["policy"] != "first_capture"} == {3735}
    assert all(row["fn"] + row["fp"] == row["errors"] for row in pooled.values())
    assert no_mirror == {"detail_tree": (5213, 1010), "two_step": (5213, 977)}
    for domain in DOMAINS:
        assert (
            pooled[domain, "two_step"]["errors"] - pooled[domain, "detail_tree"]["errors"]
            == paired[domain, "pooled"]["errors_delta"]
        )
    return pooled, paired, no_mirror



def title(fig, letter, heading, x, y):
    fig.text(x, y, letter, fontsize=11.5, fontweight="bold")
    fig.text(x + .038, y, heading, fontsize=10.2, fontweight="bold")


def rule(fig, x1, y1, x2, y2, color=RULE, width=.8):
    fig.add_artist(Line2D([x1, x2], [y1, y2], transform=fig.transFigure, color=color, lw=width))


def replay_icon(fig, x, y, name, color=SLATE):
    """Original outline glyphs for the simulated optical conditions."""
    ax = fig.add_axes([x - .014, y - .018, .028, .036])
    ax.set(xlim=(0, 1), ylim=(0, 1), aspect="equal")
    ax.axis("off")
    if name == "blur":
        for dx in (-.12, 0, .12):
            ax.add_patch(Circle((.5 + dx, .5), .24, fill=False, color=color,
                                alpha=.52 if dx else 1, lw=1.25))
    elif name == "illumination":
        ax.add_patch(Circle((.5, .5), .19, fill=False, color=color, lw=1.4))
        for x1, y1, x2, y2 in [(.5,.12,.5,.23),(.5,.77,.5,.88),(.12,.5,.23,.5),
                                (.77,.5,.88,.5),(.23,.23,.31,.31),(.69,.69,.77,.77),
                                (.23,.77,.31,.69),(.69,.31,.77,.23)]:
            ax.plot([x1,x2],[y1,y2], color=color, lw=1.3, solid_capstyle="round")
    elif name == "glare":
        ax.plot([.50,.59,.86,.59,.50,.41,.14,.41,.50],
                [.90,.60,.5,.40,.10,.40,.5,.60,.90], color=color, lw=1.4)
        ax.add_patch(Circle((.78,.75),.04,color=color))
    else:
        ax.add_patch(Circle((.50,.5),.33,fill=False,color=color,lw=1.3))
        for center, half in [(.32,.25),(.50,.28),(.68,.25)]:
            ax.plot([.50-half,.50+half],[center,center],color=color,lw=1.35,
                    solid_capstyle="round")


def replay_setup(fig):
    title(fig, "a", "Retake simulation", .033, .961)
    fig.text(.967, .961, "6,217 photos / 18 sources", ha="right", fontsize=9.4, weight="bold")
    fig.text(.167, .916, "CoFe optics", ha="center", fontsize=9.4, weight="bold")
    for x, key, name in [(.067, "blur", "Blur"), (.158, "illumination", "Uneven light"),
                         (.272, "glare", "Bright spots")]:
        replay_icon(fig, x, .885, key)
        fig.text(x, .851, name, ha="center", fontsize=8.5)
    fig.add_artist(FancyArrowPatch((.325, .885), (.365, .885),
                                   arrowstyle="-|>", mutation_scale=11, linewidth=.9,
                                   color=SLATE, transform=fig.transFigure))
    for i in range(5):
        fig.add_artist(Line2D([.395 + i * .017], [.885], marker="o", markersize=4.1,
                              color=SLATE, markerfacecolor=SLATE if i == 0 else "white",
                              linestyle="none", transform=fig.transFigure))
    fig.text(.429, .851, "20% fail", ha="center", fontsize=8.5, weight="bold")
    rule(fig, .517, .885, .658, .885, "#B5BFCC", 1.5)
    rule(fig, .552, .885, .587, .885, BLUE, 3.1)
    fig.text(.588, .851, "25–50% retained", ha="center", fontsize=8.5)
    rule(fig, .721, .845, .721, .917, "#CED5DE", .65)
    replay_icon(fig, .770, .888, "haze", PURPLE)
    fig.text(.821, .892, "+ ArcNet", fontsize=9.4, weight="bold")
    fig.text(.821, .861, "Persistent haze", fontsize=8.5)
    rule(fig, .033, .829, .967, .829)


def axis_style(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=RULE, linewidth=.7)
    ax.spines[["top", "left", "right"]].set_visible(False)
    ax.spines["bottom"].set_color("#A4B1C0")
    ax.tick_params(axis="x", length=2.6, width=.65, color="#A4B1C0", labelcolor=INK, pad=2)
    ax.tick_params(axis="y", length=0, labelcolor=INK, pad=5)


def policy_bars(fig, left, right, pooled, domain, label_rows):
    ax = fig.add_axes([left, .563, right - left, .174])
    axis_style(ax)
    positions = (4.35, 3.20, 2.13, 1.07, 0)
    for y, (policy, (_, dark, light)) in zip(positions, POLICIES.items()):
        row = pooled[domain, policy]
        fn, fp = row["fn"], row["fp"]
        ax.barh(y, fn, height=.75, color=dark, zorder=3)
        ax.barh(y, fp, left=fn, height=.75, color=light, zorder=3)
        ax.text(fn / 2, y, f"{fn:,}", ha="center", va="center", color="white",
                fontsize=8.2, weight="bold")
        ax.text(fn + fp / 2, y, f"{fp:,}", ha="center", va="center", fontsize=8.2)
        ax.text(row["errors"] + 35, y, f"{row['errors']:,}", va="center", fontsize=8.2,
                weight="bold" if policy in ("first_capture", "detail_tree", "two_step") else "normal")
    if label_rows:
        ax.set_yticks(positions, [label for label, _, _ in POLICIES.values()], fontsize=8.5)
    else:
        ax.set_yticks([])
    ax.set(xlim=(0, 2280), ylim=(-.62, 5.02), xticks=(0, 1000, 2000))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))


def comparison(fig, x, pooled, paired, domain):
    contrast = paired[domain, "pooled"]
    low, high = [100 * p for p in contrast["interval_95"]]
    detail, diag = [pooled[domain, p] for p in ("detail_tree", "two_step")]
    delta = contrast["errors_delta"]
    unit = "error" if abs(delta) == 1 else "errors"
    fig.text(x, .486, f"{signed(delta)} {unit}", fontsize=10.4, weight="bold")
    fig.text(x, .459, f"{signed(100 * contrast['error_rate_delta'], 2)} pp  [{signed(low, 2)}, {signed(high, 2)}]",
             fontsize=8.4)
    miss_delta, fp_delta = [diag[k] - detail[k] for k in ("fn", "fp")]
    fig.text(x, .432, f"{signed(miss_delta)} missed / {signed(fp_delta)} false positives", fontsize=8.4)


def source_forest(fig, paired, no_mirror):
    title(fig, "c", "Effects by source", .033, .375)
    fig.text(.967, .375, "Two-step − detail  |  95% CI", fontsize=8.5, ha="right")
    for x, label, anchor in [(.033, "Source", "left"), (.228, "Photos", "right"),
                             (.390, "CoFe", "center"), (.749, "CoFe + ArcNet", "center"),
                             (.584, "Δ errors", "right"), (.949, "Δ errors", "right")]:
        fig.text(x, .340, label, fontsize=8.5, ha=anchor, weight="bold")

    sources = sorted(SOURCE_LABELS, key=lambda name: paired[DOMAINS[0], name]["images"], reverse=True)
    assert len(sources) == 10
    assert all(paired[domain, source]["images"] >= 300 for domain in DOMAINS for source in sources)
    low_y, height = .115, .210
    row_height = height / len(sources)
    fig.add_artist(plt.Rectangle((.033, low_y + height - row_height), .934, row_height,
                                 transform=fig.transFigure, color="#EFF3F8", ec="none", zorder=-1))
    for i, (domain, x, marker, color, delta_x) in enumerate(
        zip(DOMAINS, (.263, .622), ("o", "s"), (BLUE, PURPLE), (.584, .949))
    ):
        ax = fig.add_axes([x, low_y, .252, height], facecolor="none")
        axis_style(ax)
        ax.axvline(0, color="#8896A6", linewidth=.8, zorder=2, linestyle=(0, (3, 3)))
        for y, source in enumerate(sources):
            row = paired[domain, source]
            lo, hi = [100 * p for p in row["interval_95"]]
            center = row["error_rate_delta"] * 100
            ax.plot([lo, hi], [y, y], color=color, lw=1.35 if y == 0 else .95,
                    solid_capstyle="round", zorder=3)
            ax.plot([center], [y], marker=marker, markersize=4.9 if y == 0 else 3.8,
                    color=color, markerfacecolor=color if i == 0 else "white",
                    markeredgewidth=.85, zorder=4)
            fig_y = low_y + (len(sources) - .5 - y) * row_height
            weight = "bold" if y == 0 else "normal"
            fig.text(delta_x, fig_y, signed(row["errors_delta"]) if row["errors_delta"] else "0",
                     ha="right", va="center", fontsize=8.4, weight=weight)
            if i == 0:
                fig.text(.033, fig_y, SOURCE_LABELS[source], va="center", fontsize=8.4, weight=weight)
                fig.text(.228, fig_y, f"{row['images']:,}", ha="right", va="center", fontsize=8.4, weight=weight)
        ax.set(xlim=(-4.25, 4.02), xticks=(-4, -2, 0, 2, 4), ylim=(len(sources) - .5, -.5), yticks=[])

    fig.text(.566, .059, "Error-rate difference (pp)", fontsize=8.5, ha="center")
    n, detail = no_mirror["detail_tree"]
    diagnostic = no_mirror["two_step"][1]
    rule(fig, .033, .047, .967, .047)
    fig.text(.033, .021, "CoFe without G1020 mirror", fontsize=8.7, weight="bold")
    fig.text(.967, .021, f"{n:,} photos  |  {detail:,} → {diagnostic:,} errors ({signed(diagnostic - detail)})",
             fontsize=8.7, ha="right")


def main():
    pooled, paired, no_mirror = load_run()
    plt.rcParams.update({
        "font.family": "Arial",
        "font.size": 8.4,
        "text.color": INK,
        "axes.labelcolor": INK,
        "svg.fonttype": "none",
        "svg.hashsalt": "eye-sentinel-figure-04",
        "pdf.fonttype": 42,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    })
    fig = plt.figure(figsize=(170 / 25.4, 151 / 25.4))
    replay_setup(fig)

    title(fig, "b", "Errors at matched budgets", .033, .798)
    fig.text(.967, .798, "3,735 retakes per policy", fontsize=9.1, ha="right", weight="bold")
    fig.text(.386, .750, "CoFe: partial recovery", fontsize=9.3, weight="bold", ha="center")
    fig.text(.785, .750, "CoFe + ArcNet: persistent haze", fontsize=9.3, weight="bold", ha="center")
    fig.legend(
        handles=[Patch(color=SLATE, label="Missed cases"), Patch(color=SLATE_LIGHT, label="False positives")],
        loc="center left", bbox_to_anchor=(.033, .754), frameon=False, fontsize=8.5,
        handleheight=.75, handlelength=1, borderaxespad=0, labelspacing=.42,
    )
    policy_bars(fig, .201, .565, pooled, DOMAINS[0], True)
    policy_bars(fig, .602, .967, pooled, DOMAINS[1], False)
    fig.text(.584, .510, "Screening errors", fontsize=8.5, ha="center")
    fig.text(.033, .486, "Two-step − detail", fontsize=8.6, weight="bold")
    fig.text(.033, .459, "Paired 95% CI", fontsize=8.4)
    comparison(fig, .201, pooled, paired, DOMAINS[0])
    comparison(fig, .602, pooled, paired, DOMAINS[1])
    rule(fig, .033, .409, .967, .409)
    source_forest(fig, paired, no_mirror)

    for suffix in (".svg", ".pdf", ".png"):
        fig.savefig(OUTPUT.with_suffix(suffix), dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
