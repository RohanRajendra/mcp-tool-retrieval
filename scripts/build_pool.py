"""Build the judging pool from the run files.

Writes data/pool.jsonl ({query_id, tool_id, found_by}) and data/POOL.md (stats).

Usage:
  .venv/bin/python scripts/build_pool.py
  .venv/bin/python scripts/build_pool.py --systems bm25 dense hybrid   # cut-off fallback
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr.runs import read_run  # noqa: E402

POOL_DEPTH = {"bm25": 10, "dense": 10, "hybrid": 30, "hybrid_rw": 10, "hybrid_ex": 10, "hybrid_rw_ex": 30}

Run = dict[str, list[tuple[str, float]]]


def build_pool(runs: dict[str, Run], depths: dict[str, int]) -> list[dict]:
    """Union of each system's top-`depth` per query. Sorted by query_id, tool_id."""
    found: dict[tuple[str, str], list[str]] = {}
    for system in depths:
        for qid, ranked in runs[system].items():
            for tid, _ in ranked[: depths[system]]:
                found.setdefault((qid, tid), [])
                if system not in found[(qid, tid)]:
                    found[(qid, tid)].append(system)
    return [
        {"query_id": q, "tool_id": t, "found_by": found[(q, t)]}
        for q, t in sorted(found)
    ]


def top_sets(runs: dict[str, Run], k: int = 10) -> dict[str, dict[str, set[str]]]:
    return {s: {q: {t for t, _ in r[:k]} for q, r in run.items()} for s, run in runs.items()}


def pool_md(pool: list[dict], runs: dict[str, Run], depths: dict[str, int]) -> str:
    systems = list(depths)
    qids = sorted({p["query_id"] for p in pool})
    per_q = {q: 0 for q in qids}
    for p in pool:
        per_q[p["query_id"]] += 1
    sizes = list(per_q.values())

    lines = ["# Judging pool", ""]
    lines.append("Built by `scripts/build_pool.py` from `runs/<system>.tsv`.")
    lines.append("")
    lines.append("## Pool depth per system")
    lines.append("")
    lines.append("| System | Depth |")
    lines.append("|---|---|")
    for s in systems:
        lines.append(f"| {s} | {depths[s]} |")
    lines.append("")
    lines.append("## Size")
    lines.append("")
    lines.append(f"- Queries: {len(qids)}")
    lines.append(f"- Total pairs: {len(pool)}")
    lines.append(
        f"- Pairs per query: min {min(sizes)}, mean {statistics.mean(sizes):.1f}, max {max(sizes)}"
    )
    lines.append("")

    tops = top_sets(runs, 10)
    lines.append("## Unique share of each system's top 10")
    lines.append("")
    lines.append("Share of a system's top-10 results (over all queries) that no other system has in its top 10.")
    lines.append("")
    lines.append("| System | Unique share |")
    lines.append("|---|---|")
    for s in systems:
        total = uniq = 0
        for q in qids:
            mine = tops[s].get(q, set())
            others = set().union(*(tops[o].get(q, set()) for o in systems if o != s)) if len(systems) > 1 else set()
            total += len(mine)
            uniq += len(mine - others)
        lines.append(f"| {s} | {uniq / total:.1%} |" if total else f"| {s} | n/a |")
    lines.append("")

    lines.append("## Pairwise top-10 overlap")
    lines.append("")
    lines.append("Mean over queries of |A top 10 ∩ B top 10| / 10.")
    lines.append("")
    lines.append("| | " + " | ".join(systems) + " |")
    lines.append("|---|" + "---|" * len(systems))
    for a in systems:
        row = []
        for b in systems:
            vals = [len(tops[a].get(q, set()) & tops[b].get(q, set())) / 10 for q in qids]
            row.append(f"{statistics.mean(vals):.2f}")
        lines.append(f"| {a} | " + " | ".join(row) + " |")
    lines.append("")
    lines.append("## Pairs per query")
    lines.append("")
    lines.append("| Query | Pairs |")
    lines.append("|---|---|")
    for q in qids:
        lines.append(f"| {q} | {per_q[q]} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", nargs="+", default=list(POOL_DEPTH))
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "runs")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "pool.jsonl")
    ap.add_argument("--md", type=Path, default=ROOT / "data" / "POOL.md")
    args = ap.parse_args()

    depths = {s: POOL_DEPTH[s] for s in args.systems}
    runs = {s: read_run(args.runs_dir / f"{s}.tsv") for s in depths}
    qsets = {s: set(r) for s, r in runs.items()}
    first = next(iter(qsets.values()))
    if any(qs != first for qs in qsets.values()):
        raise SystemExit(f"run files cover different queries: { {s: len(q) for s, q in qsets.items()} }")

    pool = build_pool(runs, depths)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for p in pool:
            f.write(json.dumps(p) + "\n")
    args.md.write_text(pool_md(pool, runs, depths), encoding="utf-8")
    print(f"{len(pool)} pairs over {len(first)} queries -> {args.out}, {args.md}")


if __name__ == "__main__":
    main()
