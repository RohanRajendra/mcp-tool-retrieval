"""Make the blind human-check sheet: 50 query-tool pairs, 12/13/12/13 per
Claude grade 0-3 (seed 7), in shuffled order. The sheet has no LLM grades and
no tool_id; key.csv maps pair_id back to (query_id, tool_id).
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr.data import load_tools  # noqa: E402
from mcptr.qrels import load_judgments  # noqa: E402
from mcptr.stats import stratified_sample  # noqa: E402

SHEET_COLS = ["pair_id", "query", "narrative", "server", "tool_name", "description", "parameters", "your_grade", "note"]


def param_lines(schema: dict | None) -> str:
    """One line per top-level parameter: 'name: description' (verbatim), or
    just the name when it has no description."""
    props = (schema or {}).get("properties") or {}
    out = []
    for name, spec in props.items():
        desc = (spec or {}).get("description") if isinstance(spec, dict) else None
        out.append(f"{name}: {desc}" if desc else name)
    return "\n".join(out)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--judgments", type=Path, default=ROOT / "data/judgments/claude.jsonl")
    p.add_argument("--queries", type=Path, default=ROOT / "data/queries.jsonl")
    p.add_argument("--tools", type=Path, default=ROOT / "data/tools.jsonl")
    p.add_argument("--out-dir", type=Path, default=ROOT / "data/human_check")
    p.add_argument("--per-grade", type=int, nargs=4, default=[12, 13, 12, 13], metavar="N",
                   help="pairs for Claude grades 0, 1, 2, 3")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--force", action="store_true", help="overwrite an existing sheet (loses any grades in it)")
    args = p.parse_args(argv)

    sheet_path, key_path = args.out_dir / "sheet.csv", args.out_dir / "key.csv"
    if sheet_path.exists() and not args.force:
        sys.exit(f"{sheet_path} exists and may hold your grades. Use --force to overwrite.")

    j = load_judgments(args.judgments)
    with open(args.queries, encoding="utf-8") as f:
        queries = {q["query_id"]: q for q in map(json.loads, filter(str.strip, f))}
    tools = {t["tool_id"]: t for t in load_tools(args.tools)}

    pairs = [(q, t, v["grade"]) for q in sorted(j) for t, v in sorted(j[q].items())]
    counts = dict(zip(range(4), args.per_grade))
    picked = stratified_sample(pairs, key=lambda r: r[2], counts=counts, seed=args.seed)
    short = {g: n for g, n in counts.items() if sum(r[2] == g for r in picked) < n}
    if short:
        print(f"WARNING: fewer pairs than asked for grades {sorted(short)}")
    random.Random(args.seed).shuffle(picked)  # so grade can't be read off the order

    args.out_dir.mkdir(parents=True, exist_ok=True)
    with open(sheet_path, "w", newline="", encoding="utf-8") as fs, open(key_path, "w", newline="", encoding="utf-8") as fk:
        ws = csv.DictWriter(fs, fieldnames=SHEET_COLS)
        wk = csv.DictWriter(fk, fieldnames=["pair_id", "query_id", "tool_id"])
        ws.writeheader()
        wk.writeheader()
        for i, (qid, tid, _) in enumerate(picked, 1):
            pid = f"P{i:02d}"
            q, t = queries[qid], tools[tid]
            ws.writerow({"pair_id": pid, "query": q["query"], "narrative": q["narrative"],
                         "server": t["server_id"], "tool_name": t["tool_name"],
                         "description": t.get("description") or "",
                         "parameters": param_lines(t.get("input_schema")), "your_grade": "", "note": ""})
            wk.writerow({"pair_id": pid, "query_id": qid, "tool_id": tid})
    print(f"Wrote {len(picked)} pairs to {sheet_path} and {key_path}")


if __name__ == "__main__":
    main()
