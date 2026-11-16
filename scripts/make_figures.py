"""Draw report/slide figures that compare the four models on both datasets.

Each --run is LABEL=PATH, where PATH is an `sdn-benchmark` output folder (or its metrics.csv).
Every run becomes one group of four bars, one bar per model, always in the same colour.
The exact numbers are in each run's report.md, which is the table view of these charts.

Example:
    sdn-benchmark --config configs/ddos_sdn.json      --output results/d1
    sdn-benchmark --config configs/ddos_sdn_tree.json --output results/d2
    python scripts/make_figures.py --out figures \
        --run "DDoS-SDN (2020)=results/d1" \
        --run "DDoS-SDN-Tree-MultiClass=results/d2"
"""

import argparse
from pathlib import Path
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullFormatter  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

MODELS = ["logistic_regression", "decision_tree", "random_forest", "xgboost"]
NAMES = {
    "logistic_regression": "Logistic Regression", "decision_tree": "Decision Tree",
    "random_forest": "Random Forest", "xgboost": "XGBoost",
}
# Categorical slots 1-4 of the validated palette (blue, orange, aqua, yellow). One colour per model
# in every figure, so a model never changes colour between charts.
COLORS = {"logistic_regression": "#2a78d6", "decision_tree": "#eb6834", "random_forest": "#1baf7a", "xgboost": "#eda100"}
SURFACE, INK, INK_SECONDARY, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


METRICS = ["precision", "recall", "f1", "false_positive_rate", "training_seconds", "prediction_seconds"]


def read_run(path):
    """Return one row per model with <metric>_mean / <metric>_std columns."""
    path = Path(path)
    if path.is_dir():
        path = path / "metrics.csv"
    if not path.is_file():
        raise SystemExit(f"No metrics.csv found at {path}; run sdn-benchmark first")
    table = pd.read_csv(path)
    if "f1_mean" not in table:  # single split from sdn-benchmark: keep the pooled rows only
        table = table[table["subset"] == "all"].copy()
        for metric in METRICS:
            table[f"{metric}_mean"] = table[metric]
            table[f"{metric}_std"] = np.nan
    return table.set_index("model").reindex(MODELS)


def load(specs):
    tables = []
    for spec in specs:
        if "=" not in spec:
            raise SystemExit(f"--run must look like LABEL=PATH, got: {spec}")
        label, path = spec.split("=", 1)
        table = read_run(path)
        if table["f1_mean"].isna().any():
            raise SystemExit(f"{path} does not contain all four models")
        tables.append((label, table))
    return tables


def style(ax, ylabel):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_SECONDARY)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK_SECONDARY, labelsize=9)
    ax.set_ylabel(ylabel, color=INK_SECONDARY, fontsize=10)


def grouped_bars(ax, tables, metric, ylabel, scale=1.0, log=False):
    groups, width = len(tables), 0.19
    for j, model in enumerate(MODELS):
        means = np.array([t.loc[model, f"{metric}_mean"] for _, t in tables]) * scale
        stds = np.array([t.loc[model, f"{metric}_std"] for _, t in tables], dtype=float) * scale
        x = np.arange(groups) + (j - 1.5) * width
        # The surface-coloured edge leaves a thin gap between neighbouring bars.
        ax.bar(x, means, width, color=COLORS[model], edgecolor=SURFACE, linewidth=1.5, zorder=2)
        if not np.isnan(stds).all():  # whiskers only when several seeds were run
            ax.errorbar(x, means, yerr=np.nan_to_num(stds), fmt="none", ecolor=INK, elinewidth=1, capsize=2.5, zorder=3)
    ax.set_xticks(np.arange(groups))
    ax.set_xticklabels([textwrap.fill(label, 20) for label, _ in tables], color=INK, fontsize=9)
    style(ax, ylabel)
    if log:
        ax.set_yscale("log")
        # Plain numbers on the decades only; minor tick labels add clutter.
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
        ax.yaxis.set_minor_formatter(NullFormatter())


def legend(fig):
    handles = [Patch(facecolor=COLORS[m], label=NAMES[m]) for m in MODELS]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=9,
               labelcolor=INK_SECONDARY, bbox_to_anchor=(0.5, 0.0))


def save(fig, path, title, note):
    fig.patch.set_facecolor(SURFACE)
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
    fig.text(0.01, 0.905 if note else 0, note, ha="left", fontsize=9, color=INK_SECONDARY)
    legend(fig)
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    print(f"Wrote {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="append", required=True, metavar="LABEL=PATH")
    parser.add_argument("--out", type=Path, default=Path("figures"))
    args = parser.parse_args()
    tables = load(args.run)
    args.out.mkdir(parents=True, exist_ok=True)
    if "n_seeds" in tables[0][1]:
        seeds = int(tables[0][1]["n_seeds"].iloc[0])
        note = f"Mean over {seeds} random splits; whiskers show one standard deviation."
    else:
        note = "One stratified 80/20 split (seed 42). Exact values: report.md in each results folder."
    width = max(7.5, 2.6 * len(tables) + 2)

    fig, ax = plt.subplots(figsize=(width, 4.9))
    grouped_bars(ax, tables, "f1", "F1-score (attack = positive class)")
    ax.set_ylim(0, 1.05)
    fig.subplots_adjust(bottom=0.24, top=0.82)
    save(fig, args.out / "f1.png", "F1-score by model", note)

    fig, ax = plt.subplots(figsize=(width, 4.9))
    grouped_bars(ax, tables, "false_positive_rate", "False-positive rate (%)", scale=100)
    ax.set_ylim(bottom=0)
    fig.subplots_adjust(bottom=0.24, top=0.82)
    save(fig, args.out / "fpr.png", "False alarms: share of benign traffic flagged as attack", note)

    fig, axes = plt.subplots(1, 2, figsize=(width * 1.5, 4.9))
    grouped_bars(axes[0], tables, "training_seconds", "Training time (s, log scale)", log=True)
    grouped_bars(axes[1], tables, "prediction_seconds", "Prediction time, full test set (s, log scale)", log=True)
    fig.subplots_adjust(bottom=0.26, top=0.82, wspace=0.28)
    save(fig, args.out / "timing.png", "Computational cost (single thread)", note)


if __name__ == "__main__":
    main()
