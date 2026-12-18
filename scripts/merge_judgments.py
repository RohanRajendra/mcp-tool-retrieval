#!/usr/bin/env python3
"""Merge Claude's per-query judgment files into data/judgments/claude.jsonl, after checking them.

Checks:
  - every pool pair is graded exactly once, and nothing outside the pool is marked "pool"
  - grades are 0-3; grade >= 2 has groups; grade 3 has steps; lower grades have neither
  - steps are valid step numbers for the query; group names are verb-object
  - every tool_id is in tools.jsonl; judge-added tools are graded 2 or 3

The merged file is written only if every check passes. Exit code 1 otherwise.

Usage:
    python scripts/merge_judgments.py
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DATA = ROOT / "data"
FIELDS = ["query_id", "tool_id", "grade", "groups", "steps", "reason", "source"]
GROUP_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)+$")


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def check_row(row: dict, where: str, n_steps: int | None, tool_ids: set[str]) -> list[str]:
    errs = []
    missing = [f for f in FIELDS if f not in row]
    if missing:
        return [f"{where}: missing fields {missing}"]
    g = row["grade"]
    if not isinstance(g, int) or isinstance(g, bool) or g not in (0, 1, 2, 3):
        errs.append(f"{where}: grade {g!r} is not 0-3")
        return errs
    groups, steps = row["groups"], row["steps"]
    if not isinstance(groups, list) or not all(isinstance(x, str) for x in groups):
        errs.append(f"{where}: groups must be a list of str")
    elif g >= 2 and not groups:
        errs.append(f"{where}: grade {g} without groups")
    elif g < 2 and groups:
        errs.append(f"{where}: grade {g} must have no groups")
    else:
        errs += [f"{where}: group {x!r} is not verb-object" for x in groups if not GROUP_RE.match(x)]
    if not isinstance(steps, list) or not all(isinstance(x, int) and not isinstance(x, bool) for x in steps):
        errs.append(f"{where}: steps must be a list of int")
    elif g == 3 and not steps:
        errs.append(f"{where}: grade 3 without steps")
    elif g != 3 and steps:
        errs.append(f"{where}: grade {g} must have no steps")
    elif n_steps is not None:
        errs += [f"{where}: step {x} is not in 1..{n_steps}" for x in steps if not 1 <= x <= n_steps]
    if row["tool_id"] not in tool_ids:
        errs.append(f"{where}: tool_id not in tools.jsonl")
    if row["source"] not in ("pool", "judge_added"):
        errs.append(f"{where}: source {row['source']!r} must be pool or judge_added")
    if not isinstance(row["reason"], str) or not row["reason"].strip():
        errs.append(f"{where}: empty reason")
    return errs


def merge(parts_dir: Path, pool_path: Path, tools_path: Path, queries_path: Path,
          only: set[str] | None = None) -> tuple[list[dict], list[str]]:
    """With `only`, check just those queries' part files and pool pairs."""
    tool_ids = {f"{r['server_id']}::{r['tool_name']}" for r in read_jsonl(tools_path)}
    n_steps = {q["query_id"]: len(q["step_list"]) for q in read_jsonl(queries_path)}
    pool = {(r["query_id"], r["tool_id"]) for r in read_jsonl(pool_path) if not only or r["query_id"] in only}
    errors: list[str] = []
    rows: list[dict] = []
    paths = sorted(parts_dir.glob("*.jsonl"))
    if only:
        paths = [p for p in paths if p.stem in only]
        errors += [f"{q}: no part file" for q in sorted(only - {p.stem for p in paths})]
    for path in paths:
        for i, row in enumerate(read_jsonl(path), 1):
            where = f"{path.name}:{i} {row.get('query_id')} {row.get('tool_id')}"
            if row.get("query_id") not in n_steps:
                errors.append(f"{where}: unknown query_id")
                continue
            errors += check_row(row, where, n_steps[row["query_id"]], tool_ids)
            rows.append({f: row.get(f) for f in FIELDS})
    seen = Counter((r["query_id"], r["tool_id"]) for r in rows)
    errors += [f"{q} {t}: graded {n} times" for (q, t), n in sorted(seen.items()) if n > 1]
    errors += [f"{q} {t}: pool pair not graded" for (q, t) in sorted(pool - set(seen))]
    for r in rows:
        key = (r["query_id"], r["tool_id"])
        if r["source"] == "pool" and key not in pool:
            errors.append(f"{key[0]} {key[1]}: marked pool but not in the pool")
        if r["source"] == "judge_added" and key in pool:
            errors.append(f"{key[0]} {key[1]}: marked judge_added but it is in the pool")
        if r["source"] == "judge_added" and r["grade"] in (0, 1):
            errors.append(f"{key[0]} {key[1]}: judge_added with grade {r['grade']}")
    rows.sort(key=lambda r: (r["query_id"], r["source"] != "pool", r["tool_id"]))
    return rows, errors


def report(rows: list[dict], queries_path: Path) -> str:
    grades = Counter(r["grade"] for r in rows)
    added = sum(r["source"] == "judge_added" for r in rows)
    qids = [q["query_id"] for q in read_jsonl(queries_path)]
    with3 = {r["query_id"] for r in rows if r["grade"] == 3}
    no3 = [q for q in qids if q not in with3]
    lines = [f"pairs: {len(rows)}",
             "grades: " + ", ".join(f"{g}={grades.get(g, 0)}" for g in (3, 2, 1, 0)),
             f"judge-added: {added}",
             f"queries with no grade-3 tool: {', '.join(no3) if no3 else 'none'}"]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parts", type=Path, default=DATA / "judgments" / "parts")
    ap.add_argument("--pool", type=Path, default=DATA / "pool.jsonl")
    ap.add_argument("--tools", type=Path, default=DATA / "tools.jsonl")
    ap.add_argument("--queries", type=Path, default=DATA / "queries.jsonl")
    ap.add_argument("--out", type=Path, default=DATA / "judgments" / "claude.jsonl")
    ap.add_argument("--check", nargs="+", metavar="QID", help="only check these queries' part files; write nothing")
    args = ap.parse_args()
    rows, errors = merge(args.parts, args.pool, args.tools, args.queries, set(args.check) if args.check else None)
    if args.check:
        print("\n".join(errors) if errors else f"ok: {len(rows)} rows for {', '.join(sorted(args.check))}")
        sys.exit(1 if errors else 0)
    if errors:
        print(f"{len(errors)} problems; {args.out} not written:")
        print("\n".join(f"  {e}" for e in errors))
        sys.exit(1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {args.out}")
    print(report(rows, args.queries))


if __name__ == "__main__":
    main()
