"""Run retrieval systems and write runs/<system>.tsv.

Usage:
  .venv/bin/python scripts/run_retrieval.py                       # all systems, data/queries.jsonl
  .venv/bin/python scripts/run_retrieval.py --systems bm25 dense hybrid
  .venv/bin/python scripts/run_retrieval.py --queries-txt docs/sample_queries.txt
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr.data import load_queries, load_tools  # noqa: E402
from mcptr.runs import write_run  # noqa: E402
from mcptr.systems import SYSTEMS, Context  # noqa: E402


def queries_from_txt(path: Path) -> list[dict]:
    """One query per non-empty line; lines ending in ':' are section headers and skipped."""
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.endswith(":"):
            continue
        out.append({"query_id": f"q{len(out) + 1:02d}", "query": line})
    return out


def pick_multistep(queries: list[dict]) -> dict | None:
    with_steps = [q for q in queries if isinstance(q.get("steps"), int)]
    if with_steps:
        return max(with_steps, key=lambda q: (q["steps"], -int(q["query_id"][1:])))
    return next((q for q in queries if " and " in q["query"]), None)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", nargs="+", default=list(SYSTEMS))
    ap.add_argument("--depth", type=int, default=50)
    ap.add_argument("--queries-txt", type=Path, default=None,
                    help="fallback: read plain-text queries instead of data/queries.jsonl")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "runs")
    args = ap.parse_args()

    unknown = [s for s in args.systems if s not in SYSTEMS]
    if unknown:
        ap.error(f"unknown systems {unknown}; known: {list(SYSTEMS)}")

    queries = queries_from_txt(args.queries_txt) if args.queries_txt else load_queries()
    tools = load_tools()
    ctx = Context(tools=tools, queries=queries)
    print(f"{len(tools)} tools, {len(queries)} queries")

    shown = [queries[0]]
    ms = pick_multistep(queries)
    if ms is not None and ms["query_id"] != queries[0]["query_id"]:
        shown.append(ms)

    for name in args.systems:
        t0 = time.time()
        results = SYSTEMS[name](ctx)
        missing = [q["query_id"] for q in queries if q["query_id"] not in results]
        if missing:
            raise SystemExit(f"{name}: no results for {missing}")
        out = args.out_dir / f"{name}.tsv"
        write_run(out, results, depth=args.depth)
        print(f"\n== {name}  ->  {out}  ({time.time() - t0:.1f}s)")
        for q in shown:
            print(f"  {q['query_id']}: {q['query']}")
            for rank, (tid, score) in enumerate(results[q["query_id"]][:5], start=1):
                print(f"    {rank}. {tid}  {score:.4f}")


if __name__ == "__main__":
    main()
