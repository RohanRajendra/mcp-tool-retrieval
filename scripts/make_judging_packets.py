#!/usr/bin/env python3
"""Build one judging packet per query from the pool.

For each query it writes:
  data/judging/packets/<query_id>.json  the pooled tools, shuffled (seed 13); read by both judges
  data/judging/packets/<query_id>.md    the same, readable, plus an appendix of every tool in the
                                        collection for Claude's missed-tools scan

Packets never hold ranks, scores, or which system found a tool.

Usage:
    python scripts/make_judging_packets.py
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SEED = 13
DATA = ROOT / "data"


def tool_id(rec: dict) -> str:
    return f"{rec['server_id']}::{rec['tool_name']}"


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def parameters(schema: dict | None) -> list[dict]:
    """Parameter names and descriptions, copied as they are; None when a parameter has no description."""
    props = (schema or {}).get("properties") or {}
    return [{"name": name, "description": (spec or {}).get("description")} for name, spec in props.items()]


def packet_tool(rec: dict) -> dict:
    return {
        "tool_id": tool_id(rec),
        "server_id": rec["server_id"],
        "server_name": rec["server_name"],
        "tool_name": rec["tool_name"],
        "title": rec.get("title"),
        "description": rec.get("description"),
        "parameters": parameters(rec.get("input_schema")),
    }


def shuffled(tool_ids: list[str], seed: int = SEED) -> list[str]:
    """Same order for the same set of tools, whatever order the pool file lists them in."""
    ids = sorted(set(tool_ids))
    random.Random(seed).shuffle(ids)
    return ids


def build_packet(query: dict, pool_ids: list[str], tools: dict[str, dict]) -> dict:
    missing = [t for t in pool_ids if t not in tools]
    if missing:
        raise ValueError(f"{query['query_id']}: pool tools not in tools.jsonl: {missing}")
    return {
        "query_id": query["query_id"],
        "query": query["query"],
        "narrative": query["narrative"],
        "step_list": list(query["step_list"]),
        "tools": [packet_tool(tools[t]) for t in shuffled(pool_ids)],
    }


def first_sentence(text: str | None) -> str:
    if not text:
        return "(no description)"
    line = text.strip().splitlines()[0].strip()
    m = re.search(r"(?<=[.!?])\s", line)
    return line[: m.start()] if m else line


def packet_markdown(packet: dict, all_tools: list[dict]) -> str:
    out = [
        f"# Judging packet {packet['query_id']}",
        "",
        f"**Request:** {packet['query']}",
        "",
        f"**Narrative:** {packet['narrative']}",
        "",
        "**Steps:**",
        "",
    ]
    out += [f"{i}. {step}" for i, step in enumerate(packet["step_list"], 1)]
    out += ["", f"## Pooled tools ({len(packet['tools'])})", ""]
    for n, t in enumerate(packet["tools"], 1):
        out += [f"### Tool {n}: `{t['tool_id']}`", "", f"- Server: {t['server_name']} (`{t['server_id']}`)",
                f"- Name: `{t['tool_name']}`"]
        if t["title"]:
            out.append(f"- Title: {t['title']}")
        out += ["- Description:", "", "```text", t["description"] or "(no description)", "```", ""]
        if t["parameters"]:
            out.append("- Parameters:")
            for p in t["parameters"]:
                desc = p["description"] if p["description"] is not None else "(no description)"
                out.append(f"  - `{p['name']}`: {desc}")
        else:
            out.append("- Parameters: none")
        out.append("")
    pooled = {t["tool_id"] for t in packet["tools"]}
    out += [f"## Appendix: every tool in the collection ({len(all_tools)})", "",
            "For the missed-tools scan. `[pooled]` marks tools already listed above.", ""]
    for rec in sorted(all_tools, key=tool_id):
        tid = tool_id(rec)
        mark = " [pooled]" if tid in pooled else ""
        out.append(f"- `{tid}`{mark} — {first_sentence(rec.get('description'))}")
    return "\n".join(out) + "\n"


def make_packets(queries_path: Path, pool_path: Path, tools_path: Path, out_dir: Path) -> list[str]:
    queries = read_jsonl(queries_path)
    all_tools = read_jsonl(tools_path)
    tools = {tool_id(r): r for r in all_tools}
    pool: dict[str, list[str]] = {}
    for row in read_jsonl(pool_path):
        pool.setdefault(row["query_id"], []).append(row["tool_id"])
    unknown = set(pool) - {q["query_id"] for q in queries}
    if unknown:
        raise ValueError(f"pool has queries not in the query file: {sorted(unknown)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for q in queries:
        if q["query_id"] not in pool:
            raise ValueError(f"{q['query_id']} has no pooled tools")
        packet = build_packet(q, pool[q["query_id"]], tools)
        (out_dir / f"{q['query_id']}.json").write_text(
            json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (out_dir / f"{q['query_id']}.md").write_text(packet_markdown(packet, all_tools), encoding="utf-8")
        written.append(q["query_id"])
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--queries", type=Path, default=DATA / "queries.jsonl")
    ap.add_argument("--pool", type=Path, default=DATA / "pool.jsonl")
    ap.add_argument("--tools", type=Path, default=DATA / "tools.jsonl")
    ap.add_argument("--out", type=Path, default=DATA / "judging" / "packets")
    args = ap.parse_args()
    written = make_packets(args.queries, args.pool, args.tools, args.out)
    print(f"wrote {len(written)} packets (.json + .md) to {args.out}")


if __name__ == "__main__":
    main()
