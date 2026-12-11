"""Compare two runs.

    compare_runs.py --query q07 --a hybrid --b rerank_hybrid   # top 10s side by side
    compare_runs.py --changed --a hybrid --b rerank_hybrid     # queries whose top 10 differs
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr.qrels import load_judgments  # noqa: E402
from mcptr.runs import read_run  # noqa: E402


def describe(tid: str | None, judg: dict) -> str:
    if tid is None:
        return ""
    v = judg.get(tid)
    grade = "?" if v is None else str(v["grade"])
    grp = ",".join(v["groups"]) if v and v["groups"] else "-"
    return f"[{grade}] {tid}  ({grp})"


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--query")
    p.add_argument("--changed", action="store_true")
    p.add_argument("-k", type=int, default=10)
    p.add_argument("--runs-dir", type=Path, default=ROOT / "runs")
    p.add_argument("--judgments", type=Path, default=ROOT / "data/judgments/claude.jsonl")
    args = p.parse_args(argv)
    if not args.changed and not args.query:
        p.error("give --query or --changed")

    ra = read_run(args.runs_dir / f"{args.a}.tsv")
    rb = read_run(args.runs_dir / f"{args.b}.tsv")
    j = load_judgments(args.judgments) if args.judgments.exists() else {}
    k = args.k

    if args.changed:
        print(f"Queries whose top {k} differs ({args.a} vs {args.b}):")
        for q in sorted(set(ra) | set(rb)):
            ta = [t for t, _ in ra.get(q, [])[:k]]
            tb = [t for t, _ in rb.get(q, [])[:k]]
            if ta != tb:
                entered, left = len(set(tb) - set(ta)), len(set(ta) - set(tb))
                kind = "reordered only" if not entered else f"{entered} in, {left} out"
                print(f"{q}\t{kind}")
        return

    q = args.query
    ta = [t for t, _ in ra.get(q, [])[:k]]
    tb = [t for t, _ in rb.get(q, [])[:k]]
    jq = j.get(q, {})
    w = max([len(describe(t, jq)) for t in ta] + [len(args.a)]) + 2
    print(f"{q}   [grade] server::tool (groups)")
    print(f"rank  {args.a:<{w}}{args.b}")
    for i in range(max(len(ta), len(tb))):
        a = describe(ta[i] if i < len(ta) else None, jq)
        b = describe(tb[i] if i < len(tb) else None, jq)
        print(f"{i + 1:>4}  {a:<{w}}{b}")


if __name__ == "__main__":
    main()
