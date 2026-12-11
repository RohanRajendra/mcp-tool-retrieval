"""Score every run on the Claude judgments, build the reranked runs by
cross-validation, and write summary tables and significance tests.

Reads only local files (never Gemini). Example:
    .venv/bin/python scripts/evaluate.py
    .venv/bin/python scripts/evaluate.py --systems bm25 dense hybrid rerank_hybrid
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr.metrics import (  # noqa: E402
    alpha_ndcg_at_k,
    ndcg_at_k,
    recall_at_k,
    redundancy_at_k,
    step_coverage_at_k,
    unjudged_at_k,
)
from mcptr.qrels import grades, groups, load_judgments, tool_steps  # noqa: E402
from mcptr.rerank import DEPTH, cross_validate, embedding_sim  # noqa: E402
from mcptr.runs import read_run, write_run  # noqa: E402
from mcptr.stats import paired_randomization_test  # noqa: E402

SYSTEM_ORDER = [
    "bm25", "dense", "hybrid", "hybrid_rw", "hybrid_ex", "hybrid_rw_ex",
    "rerank_hybrid", "rerank_hybrid_rw_ex",
]
RERANKED = {"rerank_hybrid": "hybrid", "rerank_hybrid_rw_ex": "hybrid_rw_ex"}
METRICS = ["ndcg@10", "recall@10", "alpha_ndcg@10", "redundancy@10", "step_coverage@10", "unjudged@10"]
SIG_METRICS = ["ndcg@10", "recall@10", "alpha_ndcg@10", "step_coverage@10"]
SIG_PAIRS = [
    ("bm25", "dense"), ("bm25", "hybrid"), ("dense", "hybrid"),
    ("hybrid", "hybrid_rw"), ("hybrid", "hybrid_ex"), ("hybrid", "hybrid_rw_ex"),
    ("rerank_hybrid", "hybrid"), ("rerank_hybrid_rw_ex", "hybrid_rw_ex"),
]


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs-dir", type=Path, default=ROOT / "runs")
    p.add_argument("--judgments", type=Path, default=ROOT / "data/judgments/claude.jsonl")
    p.add_argument("--queries", type=Path, default=ROOT / "data/queries.jsonl")
    p.add_argument("--results-dir", type=Path, default=ROOT / "results")
    p.add_argument("--systems", nargs="+", help="only these systems (default: every run found, plus reranked ones)")
    p.add_argument("--embeddings", type=Path,
                   help="JSON {tool_id: vector} for the reranker (tests). Default: cached bge doc embeddings")
    p.add_argument("--n-perm", type=int, default=10000, help="randomization-test trials")
    return p.parse_args(argv)


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_sim(emb_path: Path | None):
    if emb_path is not None:
        import numpy as np

        data = json.loads(emb_path.read_text())
        ids = list(data)
        return embedding_sim(ids, np.array([data[t] for t in ids], dtype=float))
    from mcptr.data import load_tools, tool_text
    from mcptr.dense import DenseEncoder, embed_cached

    tools = load_tools()
    ids = [t["tool_id"] for t in tools]
    matrix = embed_cached(DenseEncoder(), "doc", ids, [tool_text(t) for t in tools])
    return embedding_sim(ids, matrix)


def order_systems(names) -> list[str]:
    names = set(names)
    return [s for s in SYSTEM_ORDER if s in names] + sorted(names - set(SYSTEM_ORDER))


def score_query(ranked: list[str], j, q: dict) -> dict:
    qid = q["query_id"]
    g = grades(j, qid)
    return {
        "ndcg@10": ndcg_at_k(ranked, g),
        "recall@10": recall_at_k(ranked, g),
        "alpha_ndcg@10": alpha_ndcg_at_k(ranked, g, groups(j, qid)),
        "redundancy@10": redundancy_at_k(ranked, g, groups(j, qid)),
        "step_coverage@10": step_coverage_at_k(ranked, tool_steps(j, qid), int(q["steps"])),
        "unjudged@10": unjudged_at_k(ranked, g),
    }


def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else float("nan")


def fmt(x, nd=3):
    return "" if x is None else f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def md_table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(fmt(c) for c in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def build_reranked(args, wanted, runs, j, qids, results_dir) -> None:
    todo = [(r, b) for r, b in RERANKED.items() if (wanted is None or r in wanted) and b in runs]
    if not todo:
        return
    sim = load_sim(args.embeddings)
    cv_rows = []
    for name, base in todo:
        reranked, records = cross_validate(qids, runs[base], sim, j)
        # Score = 1/rank so the TSV order is the reranked order.
        out = {q: [(t, 1.0 / i) for i, t in enumerate(r, 1)] for q, r in reranked.items()}
        write_run(args.runs_dir / f"{name}.tsv", out, depth=DEPTH)
        runs[name] = {q: [(t, s) for t, s in v] for q, v in out.items()}
        for rec in records:
            cv_rows.append({"system": name, "base": base, "fold": rec["fold"], "lambda": rec["lambda"],
                            "train_alpha_ndcg@10": f"{rec['train_score']:.4f}",
                            "test_alpha_ndcg@10": f"{rec['test_score']:.4f}",
                            "test_queries": " ".join(sorted(rec["test_qids"]))})
    with open(results_dir / "rerank_cv.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cv_rows[0]))
        w.writeheader()
        w.writerows(cv_rows)


def main(argv=None) -> None:
    args = parse_args(argv)
    res = args.results_dir
    res.mkdir(parents=True, exist_ok=True)
    j = load_judgments(args.judgments)
    queries = [q for q in read_jsonl(args.queries) if q["query_id"] in j]
    missing = [q["query_id"] for q in read_jsonl(args.queries) if q["query_id"] not in j]
    if missing:
        print(f"WARNING: no judgments for {missing}; they are left out.")
    qids = [q["query_id"] for q in queries]
    wanted = set(args.systems) if args.systems else None

    runs = {}
    for path in sorted(args.runs_dir.glob("*.tsv")):
        name = path.stem
        if name in RERANKED:
            continue  # always rebuilt from its base run
        if wanted is None or name in wanted:
            runs[name] = read_run(path)
    build_reranked(args, wanted, runs, j, qids, res)
    if wanted:
        for s in wanted - set(runs):
            print(f"WARNING: no run for {s}")
    systems = order_systems(runs)

    # Per-query table.
    per: dict[str, dict[str, dict]] = {}
    rows = []
    for s in systems:
        per[s] = {}
        for q in queries:
            ranked = [t for t, _ in runs[s].get(q["query_id"], [])]
            m = score_query(ranked, j, q)
            per[s][q["query_id"]] = m
            rows.append({"system": s, "query_id": q["query_id"], "category": q["category"],
                         "steps": q["steps"], **{k: fmt(v, 6) for k, v in m.items()}})
    with open(res / "per_query.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["system", "query_id", "category", "steps", *METRICS])
        w.writeheader()
        w.writerows(rows)

    # Summary.
    summary = []
    for s in systems:
        vals = per[s].values()
        summary.append({
            "system": s,
            "n_queries": len(per[s]),
            "ndcg@10": mean(v["ndcg@10"] for v in vals),
            "recall@10": mean(v["recall@10"] for v in vals),
            "recall_n": sum(v["recall@10"] is not None for v in vals),
            "alpha_ndcg@10": mean(v["alpha_ndcg@10"] for v in vals),
            "redundancy@10": mean(v["redundancy@10"] for v in vals),
            "step_coverage@10": mean(v["step_coverage@10"] for v in vals),
            "unjudged@10": sum(v["unjudged@10"] for v in vals),
        })
    cols = list(summary[0]) if summary else ["system"]
    with open(res / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows([{k: fmt(v, 6) for k, v in r.items()} for r in summary])
    n_q = len(queries)
    excluded = n_q - (summary[0]["recall_n"] if summary else 0)
    md = [f"# Summary ({n_q} queries, Claude judgments)\n",
          "Means over queries. Redundancy@10 = mean count of top-10 tools that repeat a job already shown. "
          "Unjudged@10 = total unjudged tools in all top 10s (should be 0).\n",
          f"Recall@10 leaves out {excluded} {'query' if excluded == 1 else 'queries'} with no tool graded 2 or 3.\n",
          md_table(["system", "nDCG@10", "Recall@10", "α-nDCG@10", "redundancy@10", "step cov@10", "unjudged@10"],
                   [[r["system"], r["ndcg@10"], r["recall@10"], r["alpha_ndcg@10"], r["redundancy@10"],
                     r["step_coverage@10"], r["unjudged@10"]] for r in summary])]
    (res / "summary.md").write_text("\n".join(md))

    # By category (a multi-category query counts in each).
    cats = sorted({c.strip() for q in queries for c in q["category"].split(",") if c.strip()})
    crow = []
    for c in cats:
        in_c = [q["query_id"] for q in queries if c in [x.strip() for x in q["category"].split(",")]]
        crow.append([c, len(in_c)] + [mean(per[s][qid]["ndcg@10"] for qid in in_c) for s in systems])
    (res / "by_category.md").write_text(
        "# nDCG@10 by category\n\nA query with several categories counts in each one.\n\n"
        + md_table(["category", "n", *systems], crow))

    # Single- vs multi-step.
    groups_ = {"1 step": [q["query_id"] for q in queries if int(q["steps"]) == 1],
               "2+ steps": [q["query_id"] for q in queries if int(q["steps"]) > 1]}
    srows = []
    for s in systems:
        for label, ids in groups_.items():
            srows.append([s, label, len(ids)] + [mean(per[s][i][m] for i in ids) for m in SIG_METRICS])
    (res / "single_vs_multi.md").write_text(
        "# Single-step vs multi-step queries\n\n"
        + md_table(["system", "queries", "n", "nDCG@10", "Recall@10", "α-nDCG@10", "step cov@10"], srows))

    # Significance.
    sig_rows = []
    for a, b in SIG_PAIRS:
        if a not in per or b not in per:
            continue
        for m in SIG_METRICS:
            ids = [i for i in qids if per[a][i][m] is not None and per[b][i][m] is not None]
            xa = [per[a][i][m] for i in ids]
            xb = [per[b][i][m] for i in ids]
            p = paired_randomization_test(xa, xb, n=args.n_perm, seed=13)
            sig_rows.append([f"{a} vs {b}", m, len(ids), mean(xa), mean(xb), mean(xa) - mean(xb) if ids else None,
                             f"{p:.4f}" + (" *" if p < 0.05 else "")])
    (res / "significance.md").write_text(
        "# Paired randomization tests\n\n"
        f"Two-sided, {args.n_perm} sign flips, seed 13. Raw p-values; * marks p < 0.05. "
        f"We run {len(sig_rows)} tests here without correcting for multiple comparisons, so a few "
        "p < 0.05 results could be chance.\n\n"
        + md_table(["comparison", "metric", "n", "mean A", "mean B", "A − B", "p"], sig_rows))

    print((res / "summary.md").read_text())
    bad = [r["system"] for r in summary if r["unjudged@10"]]
    if bad:
        print(f"WARNING: unjudged tools in the top 10 for {bad}. The pool missed something.")


if __name__ == "__main__":
    main()
