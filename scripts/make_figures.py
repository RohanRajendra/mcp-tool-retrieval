"""Slide figures from results/per_query.csv (PNG, 150 dpi, large fonts).
The same color per system in every figure."""
from __future__ import annotations

import argparse
import csv
import math
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

SYSTEM_ORDER = ["bm25", "dense", "hybrid", "hybrid_rw", "hybrid_ex", "hybrid_rw_ex",
                "rerank_hybrid", "rerank_hybrid_rw_ex"]
COLORS = {  # colorblind-safe (Okabe-Ito + two extras), fixed per system
    "bm25": "#999999", "dense": "#56B4E9", "hybrid": "#0072B2", "hybrid_rw": "#E69F00",
    "hybrid_ex": "#009E73", "hybrid_rw_ex": "#D55E00", "rerank_hybrid": "#CC79A7",
    "rerank_hybrid_rw_ex": "#7B3294",
}
MAIN = [("ndcg@10", "nDCG@10"), ("recall@10", "Recall@10"), ("alpha_ndcg@10", "α-nDCG@10"),
        ("step_coverage@10", "Step coverage@10")]

plt.rcParams.update({"font.size": 15, "axes.titlesize": 18, "axes.labelsize": 16,
                     "legend.fontsize": 13, "xtick.labelsize": 14, "ytick.labelsize": 14})


def read_per_query(path: Path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def vals(rows, system, metric, pred=lambda r: True) -> list[float]:
    return [float(r[metric]) for r in rows if r["system"] == system and r[metric] != "" and pred(r)]


def mean_se(xs: list[float]) -> tuple[float, float]:
    if not xs:
        return float("nan"), 0.0
    m = statistics.fmean(xs)
    se = statistics.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else 0.0
    return m, se


def grouped_bars(ax, groups: list[str], systems: list[str], data: dict, ylabel: str):
    width = 0.8 / max(1, len(systems))
    for i, s in enumerate(systems):
        xs = [g + (i - (len(systems) - 1) / 2) * width for g in range(len(groups))]
        ms = [data[(s, g)][0] for g in groups]
        ses = [data[(s, g)][1] for g in groups]
        ax.bar(xs, ms, width, yerr=ses, capsize=3, color=COLORS.get(s, "#333333"), label=s)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)


def save(fig, path: Path):
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"wrote {path}")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--per-query", type=Path, default=ROOT / "results/per_query.csv")
    p.add_argument("--out-dir", type=Path, default=ROOT / "results/figures")
    args = p.parse_args(argv)
    rows = read_per_query(args.per_query)
    present = {r["system"] for r in rows}
    systems = [s for s in SYSTEM_ORDER if s in present] + sorted(present - set(SYSTEM_ORDER))
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)

    # 1. Main metrics.
    data = {(s, label): mean_se(vals(rows, s, m)) for s in systems for m, label in MAIN}
    fig, ax = plt.subplots(figsize=(14, 6.5))
    grouped_bars(ax, [label for _, label in MAIN], systems, data, "Mean over queries (± 1 SE)")
    ax.set_ylim(0, 1.05)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
    ax.set_title("Retrieval quality by system")
    save(fig, out / "main_metrics.png")

    # 2. Redundancy.
    fig, ax = plt.subplots(figsize=(12, 6))
    ms = [mean_se(vals(rows, s, "redundancy@10")) for s in systems]
    ax.bar(range(len(systems)), [m for m, _ in ms], yerr=[e for _, e in ms], capsize=4,
           color=[COLORS.get(s, "#333333") for s in systems])
    ax.set_xticks(range(len(systems)))
    ax.set_xticklabels(systems, rotation=30, ha="right")
    ax.set_ylabel("Redundant tools in top 10 (mean)")
    ax.set_title("Relevant tools in the top 10 that repeat a job already shown")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, out / "redundancy.png")

    # 3. By category (a multi-category query counts in each).
    cat_sys = [s for s in ("bm25", "hybrid", "hybrid_rw_ex") if s in present]
    cats = sorted({c.strip() for r in rows for c in r["category"].split(",") if c.strip()})

    def in_cat(c):
        return lambda r: c in [x.strip() for x in r["category"].split(",")]

    data = {(s, c): mean_se(vals(rows, s, "ndcg@10", in_cat(c))) for s in cat_sys for c in cats}
    fig, ax = plt.subplots(figsize=(max(10, 1.6 * len(cats)), 6.5))
    grouped_bars(ax, cats, cat_sys, data, "nDCG@10 (± 1 SE)")
    ax.set_xticklabels(cats, rotation=30, ha="right")
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False)
    ax.set_title("nDCG@10 by category")
    save(fig, out / "by_category.png")

    # 4. Single vs multi-step.
    sm_sys = [s for s in ("hybrid", "hybrid_rw", "hybrid_rw_ex") if s in present]
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    for ax, (m, label) in zip(axes, [("ndcg@10", "nDCG@10"), ("step_coverage@10", "Step coverage@10")]):
        buckets = {"1 step": lambda r: int(r["steps"]) == 1, "2+ steps": lambda r: int(r["steps"]) > 1}
        data = {(s, b): mean_se(vals(rows, s, m, f)) for s in sm_sys for b, f in buckets.items()}
        grouped_bars(ax, list(buckets), sm_sys, data, label + " (± 1 SE)")
        ax.set_title(label)
        ax.set_ylim(0, 1.05)
    axes[0].legend(frameon=False, loc="upper left", ncol=3, fontsize=12)
    save(fig, out / "single_vs_multistep.png")


if __name__ == "__main__":
    main()
