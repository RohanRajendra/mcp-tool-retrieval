"""One simple slide chart: nDCG@10 for the six retrieval systems.

Reads results/per_query.csv and writes results/figures/headline_ndcg.png.
It doesn't change any other figure. The two systems the talk compares
(hybrid and hybrid_rw_ex) keep their colors from make_figures.py; the rest are gray.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import matplotlib.pyplot as plt  # noqa: E402

from make_figures import COLORS, mean_se, read_per_query, vals  # noqa: E402  (also sets Agg + fonts)
from mcptr.stats import paired_randomization_test  # noqa: E402

ROWS = [  # (system, label), top to bottom in pipeline order
    ("bm25", "BM25"),
    ("dense", "Dense (bge-large)"),
    ("hybrid", "Hybrid (BM25 + dense, RRF)"),
    ("hybrid_rw", "+ query rewriting"),
    ("hybrid_ex", "+ tool expansion"),
    ("hybrid_rw_ex", "+ both (agent-style)"),
]
GRAY = "#C4C4C4"
INK = "#222222"
MUTED = "#666666"
METRIC = "ndcg@10"


def per_query_by_id(rows, system):
    return {r["query_id"]: float(r[METRIC]) for r in rows if r["system"] == system}


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--per-query", type=Path, default=ROOT / "results" / "per_query.csv")
    p.add_argument("--out", type=Path, default=ROOT / "results" / "figures" / "headline_ndcg.png")
    args = p.parse_args(argv)

    rows = read_per_query(args.per_query)
    means = {s: mean_se(vals(rows, s, METRIC))[0] for s, _ in ROWS}
    n = len(per_query_by_id(rows, "hybrid"))

    base, best = per_query_by_id(rows, "hybrid"), per_query_by_id(rows, "hybrid_rw_ex")
    qids = sorted(base)
    pval = paired_randomization_test([best[q] for q in qids], [base[q] for q in qids])
    gain = means["hybrid_rw_ex"] - means["hybrid"]

    fig, ax = plt.subplots(figsize=(12, 6.2))
    ys = list(range(len(ROWS)))[::-1]  # first row on top
    colors = [COLORS[s] if s in ("hybrid", "hybrid_rw_ex") else GRAY for s, _ in ROWS]
    ax.barh(ys, [means[s] for s, _ in ROWS], height=0.62, color=colors)

    for y, (s, _) in zip(ys, ROWS):
        ax.text(means[s] + 0.012, y, f"{means[s]:.3f}", va="center", ha="left",
                color=INK, fontsize=16, fontweight="bold" if s == "hybrid_rw_ex" else "normal")
    y_best = ys[-1]
    ax.text(means["hybrid_rw_ex"] + 0.14, y_best,
            f"+{gain:.3f} vs hybrid\np = {pval:.4f}", va="center", ha="left", color=INK, fontsize=15)

    ax.set_yticks(ys)
    ax.set_yticklabels([label for _, label in ROWS])
    ax.axhline(ys[2] - 0.5, color=MUTED, linewidth=0.8, linestyle=(0, (4, 4)))
    ax.text(1.18, ys[2] - 0.32, "contract baselines ↑", ha="right", va="bottom", color=MUTED, fontsize=12)
    ax.text(1.18, ys[2] - 0.68, "agent-style upgrades ↓", ha="right", va="top", color=MUTED, fontsize=12)

    ax.set_xlim(0, 1.18)  # room for labels; ticks stop at 1.0, the maximum
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel(f"nDCG@10 (mean over {n} queries; 1 = perfect top 10)")
    ax.set_title("nDCG@10 by retrieval system")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(True, color="#E6E6E6", linewidth=0.8)
    ax.set_axisbelow(True)

    fig.text(0.01, 0.01,
             "Grades by an LLM judge (Claude Opus 5.5); a human check of 50 pairs agrees (weighted kappa 0.818).\n"
             "Rerankers left out (no significant change). p: two-sided paired randomization test, 10,000 sign flips.",
             fontsize=10.5, color=MUTED, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    plt.close(fig)
    print(f"wrote {args.out}  (hybrid {means['hybrid']:.3f}, hybrid_rw_ex {means['hybrid_rw_ex']:.3f}, p = {pval:.4f})")


if __name__ == "__main__":
    main()
