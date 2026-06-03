#!/usr/bin/env python3
"""Generate Phase 6 charts from Phase 5 experiment results.

Produces three charts:
  A: Normalized algorithm comparison (grouped bar)
  B: Waiting-time CDF (faceted 4-panel, symlog scale)
  C: RR quantum sensitivity (multi-line with annotations)

Usage:
  .venv/Scripts/python plot_results.py              # all plots
  .venv/Scripts/python plot_results.py --plot cdf   # just one
"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

# ═══════════════════════════════════════════════════════════════════════════
# Global style
# ═══════════════════════════════════════════════════════════════════════════

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 12,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "legend.frameon": False,
    "legend.fontsize": 10,
    "figure.titlesize": 16,
    "figure.titleweight": "bold",
})

CHART_DIR = Path("charts")

ALGO_COLORS = {
    "FCFS":    "#4472C4",
    "SJF":     "#2CA02C",
    "RR_q=2":  "#D62728",
    "RR_q=5":  "#FF7F0E",
    "RR_q=10": "#9467BD",
}

GROUP_COLORS = {
    "short":  "#1F77B4",
    "medium": "#8C564B",   # brown — avoids collision with RR_q=5 orange
    "long":   "#2CA02C",
    "mixed":  "#D62728",
}

ALGO_ORDER = ["FCFS", "SJF", "RR_q=2", "RR_q=5", "RR_q=10"]
GROUP_ORDER = ["short", "medium", "long", "mixed"]
GROUP_LABELS = {
    "short":  "Short  (<=50 s, n=200)",
    "medium": "Medium (50-5000 s, n=1000)",
    "long":   "Long   (>5000 s, n=600)",
    "mixed":  "Mixed  (all, n=2000)",
}


# ═══════════════════════════════════════════════════════════════════════════
# Data loading
# ═══════════════════════════════════════════════════════════════════════════

def load_all_results():
    """Return results[group][algo] = {"summary": dict, "jobs": DataFrame}."""
    results = {}
    for group in GROUP_ORDER:
        results[group] = {}
        for algo in ALGO_ORDER:
            summary_path = Path(f"results/{group}/{algo}_summary.json")
            jobs_path = Path(f"results/{group}/{algo}_jobs.csv")
            if summary_path.exists():
                with open(summary_path) as f:
                    results[group][algo] = {
                        "summary": json.load(f),
                        "jobs": pd.read_csv(jobs_path),
                    }
    return results


# ═══════════════════════════════════════════════════════════════════════════
# Chart A: Normalized Algorithm Comparison (Grouped Bar)
# ═══════════════════════════════════════════════════════════════════════════

def plot_normalized_comparison(results):
    fig, ax = plt.subplots(figsize=(12, 6))

    n_groups = len(GROUP_ORDER)
    n_algos = len(ALGO_ORDER)
    bar_width = 0.16
    group_spacing = 0.08

    x = np.arange(n_groups) * (n_algos * bar_width + group_spacing)

    for j, algo in enumerate(ALGO_ORDER):
        values = []
        for group in GROUP_ORDER:
            fcfs = results[group]["FCFS"]["summary"]["avg_waiting_time"]
            algo_wait = results[group][algo]["summary"]["avg_waiting_time"]
            values.append(algo_wait / fcfs if fcfs > 0 else 0)

        bars = ax.bar(
            x + j * bar_width, values, bar_width,
            color=ALGO_COLORS[algo], label=algo, zorder=3,
        )

        # Label bars > 1.5x (and short group values for context)
        for i, (bar, val) in enumerate(zip(bars, values)):
            if val > 1.5:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.03,
                        f"{val:.2f}x", ha="center", va="bottom", fontsize=8, fontweight="bold")

    # Short-group absolute annotations below the bars
    for j, algo in enumerate(ALGO_ORDER):
        abs_wait = results["short"][algo]["summary"]["avg_waiting_time"]
        bar_center = x[0] + j * bar_width
        ax.text(bar_center, -0.08, f"{abs_wait:.0f}s", ha="center", va="top",
                fontsize=7, color="#666666", rotation=90)

    ax.text(x[0] + (n_algos - 1) * bar_width / 2, -0.35,
            "short-group\nabs. values", ha="center", fontsize=7, color="#999999")

    # Reference line at 1.0
    ax.axhline(y=1.0, color="#888888", linestyle="--", linewidth=1.0, zorder=1)
    ax.text(x[-1] + n_algos * bar_width + 0.3, 1.0, "FCFS baseline",
            fontsize=9, color="#888888", va="center")

    # Axes
    ax.set_xticks(x + (n_algos - 1) * bar_width / 2)
    ax.set_xticklabels([GROUP_LABELS[g] for g in GROUP_ORDER], fontsize=10)
    ax.set_ylabel("Avg Waiting Time / FCFS Avg Waiting Time")
    ax.set_xlabel("Job-Length Group")
    ax.set_title("Algorithm Efficiency Relative to FCFS")

    # Grid
    ax.yaxis.set_major_locator(mticker.MultipleLocator(0.5))
    ax.grid(axis="y", color="#E0E0E0", linewidth=0.5, zorder=0)

    ax.legend(title="Algorithm", loc="upper left", bbox_to_anchor=(1.01, 1),
              borderaxespad=0, fontsize=10)
    ax.set_ylim(-0.5, max(2.2, ax.get_ylim()[1]))

    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    fig.savefig(CHART_DIR / "normalized_comparison.png")
    fig.savefig(CHART_DIR / "normalized_comparison.pdf")
    plt.close(fig)
    print("Chart A saved: normalized_comparison.png / .pdf")


# ═══════════════════════════════════════════════════════════════════════════
# Chart B: Waiting-Time CDF (Faceted 4-Panel, symlog scale)
# ═══════════════════════════════════════════════════════════════════════════

def plot_cdf(results):
    fig, axes = plt.subplots(2, 2, figsize=(14, 11))
    axes = axes.flatten()

    for idx, group in enumerate(GROUP_ORDER):
        ax = axes[idx]

        for algo in ALGO_ORDER:
            waits = results[group][algo]["jobs"]["waiting_time"].values
            # symlog handles zeros natively — no epsilon hack needed
            sorted_w = np.sort(waits)
            cdf = np.arange(1, len(sorted_w) + 1) / len(sorted_w)
            ax.plot(sorted_w, cdf, color=ALGO_COLORS[algo], linewidth=1.5, label=algo)

        ax.set_xscale("symlog", linthresh=1.0, linscale=0.5)
        ax.set_title(GROUP_LABELS[group], fontsize=11, fontweight="bold")
        ax.set_ylim(0, 1.02)
        ax.grid(color="#E8E8E8", linewidth=0.4, which="both")

        # Minor tick labels on log portion
        ax.xaxis.set_minor_locator(mticker.LogLocator(subs="all"))

    # Shared axis labels
    fig.supxlabel("Waiting Time (seconds, symlog scale)", fontsize=12)
    fig.supylabel("Cumulative Probability", fontsize=12)
    fig.suptitle("Cumulative Distribution of Waiting Times by Job-Length Group",
                 fontsize=14, fontweight="bold", y=0.98)

    # Single legend below panels
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=10,
               bbox_to_anchor=(0.5, -0.03), borderaxespad=0)

    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    CHART_DIR.mkdir(exist_ok=True)
    fig.savefig(CHART_DIR / "cdf_waiting_times.png")
    fig.savefig(CHART_DIR / "cdf_waiting_times.pdf")
    plt.close(fig)
    print("Chart B saved: cdf_waiting_times.png / .pdf")


# ═══════════════════════════════════════════════════════════════════════════
# Chart C: RR Quantum Sensitivity (Multi-Line with Annotations)
# ═══════════════════════════════════════════════════════════════════════════

def plot_quantum_sensitivity(results):
    fig, ax = plt.subplots(figsize=(10, 6))

    quanta = [2, 5, 10]
    rr_algos = ["RR_q=2", "RR_q=5", "RR_q=10"]

    for group in GROUP_ORDER:
        values = []
        fcfs_wait = results[group]["FCFS"]["summary"]["avg_waiting_time"]
        for algo in rr_algos:
            rr_wait = results[group][algo]["summary"]["avg_waiting_time"]
            values.append(rr_wait / fcfs_wait if fcfs_wait > 0 else 0)

        ax.plot(quanta, values, color=GROUP_COLORS[group], linewidth=2.0,
                marker="o", markersize=8, markerfacecolor="white",
                markeredgewidth=2, label=group.capitalize(), zorder=4)

        # Annotate group name at rightmost point
        ax.annotate(group.capitalize(), xy=(quanta[-1], values[-1]),
                    xytext=(12, 0), textcoords="offset points",
                    fontsize=10, fontweight="bold", color=GROUP_COLORS[group],
                    va="center")

        # Annotate % spread for short group
        if group == "short":
            spread = (values[0] - values[-1]) / values[-1] * 100
            ax.annotate(f"q-effect: {spread:.0f}% spread",
                        xy=(quanta[1], values[1]),
                        xytext=(25, -15), textcoords="offset points",
                        fontsize=9, color=GROUP_COLORS[group],
                        arrowprops=dict(arrowstyle="->", color=GROUP_COLORS[group], lw=0.8))

        # Annotate the flat groups
        if group in ("medium", "long", "mixed"):
            spread = abs(values[0] - values[-1]) / max(values[0], 1) * 100
            ax.annotate(f"q-irrelevant zone\n(spread <{spread:.1f}%)",
                        xy=(quanta[1], values[1]),
                        xytext=(20, 12), textcoords="offset points",
                        fontsize=8, color="#999999", ha="center")

    # Reference line
    ax.axhline(y=1.0, color="#888888", linestyle="--", linewidth=1.0, zorder=1)
    ax.text(10.5, 1.0, "FCFS baseline", fontsize=9, color="#888888", va="bottom", ha="right")

    # Axes
    ax.set_xscale("log")
    ax.set_xticks(quanta)
    ax.set_xticklabels([str(q) for q in quanta])
    ax.set_xlabel("Time Quantum q (seconds, log scale)")
    ax.set_ylabel("Avg Waiting Time / FCFS Baseline")
    ax.set_title("RR Quantum Sensitivity Decays with Job Length")

    ax.set_ylim(bottom=0.15, top=2.0)
    ax.grid(color="#E0E0E0", linewidth=0.5, zorder=0)

    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    fig.savefig(CHART_DIR / "quantum_sensitivity.png")
    fig.savefig(CHART_DIR / "quantum_sensitivity.pdf")
    plt.close(fig)
    print("Chart C saved: quantum_sensitivity.png / .pdf")


# ═══════════════════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Generate Phase 6 charts")
    parser.add_argument("--plot", choices=["bar", "cdf", "quantum"],
                        help="Generate a single plot (default: all)")
    args = parser.parse_args()

    print("Loading results...")
    results = load_all_results()

    if args.plot is None or args.plot == "bar":
        plot_normalized_comparison(results)
    if args.plot is None or args.plot == "cdf":
        plot_cdf(results)
    if args.plot is None or args.plot == "quantum":
        plot_quantum_sensitivity(results)

    if args.plot is None:
        print(f"\nAll charts saved to {CHART_DIR.resolve()}/")


if __name__ == "__main__":
    main()
