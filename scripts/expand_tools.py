"""Tool expansion: Gemini writes 5 example requests per tool (Re-Invoke / Tool2Vec style).

The expander sees only tool_id, tool_name, description and parameter names.
It never sees any query.

Usage:
  .venv/bin/python scripts/expand_tools.py --dry-run
  .venv/bin/python scripts/expand_tools.py --limit-batches 1
  .venv/bin/python scripts/expand_tools.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr import gemini  # noqa: E402
from mcptr.data import load_tools  # noqa: E402

JOB = "expand_tools"
PROMPT_FILE = "prompts/expand_tools.md"
OUT = ROOT / "data" / "expansions.jsonl"
QUERIES = ROOT / "data" / "queries.jsonl"
BATCH_SIZE = 40
MAX_OUTPUT_TOKENS = 8000
EST_OUTPUT_TOKENS = 6000  # 40 tools x 5 examples x ~15 tokens, plus thinking
N_EXAMPLES = 5

SCHEMA = {
    "type": "object",
    "properties": {
        "tools": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tool_id": {"type": "string"},
                    "examples": {"type": "array", "items": {"type": "string"},
                                 "minItems": N_EXAMPLES, "maxItems": N_EXAMPLES},
                },
                "required": ["tool_id", "examples"],
            },
        }
    },
    "required": ["tools"],
}


def param_names(tool: dict) -> list[str]:
    schema = tool.get("input_schema") or {}
    props = schema.get("properties") or {}
    return list(props.keys()) if isinstance(props, dict) else []


def tool_line(tool: dict) -> str:
    return json.dumps({
        "tool_id": tool["tool_id"],
        "tool_name": tool["tool_name"],
        "description": tool.get("description") or "",
        "parameters": param_names(tool),
    }, ensure_ascii=False)


def build_prompt(instructions: str, tools: list[dict]) -> str:
    return instructions.rstrip() + "\n\n" + "\n".join(tool_line(t) for t in tools) + "\n"


def make_batches(tools: list[dict], size: int = BATCH_SIZE) -> list[tuple[str, list[dict]]]:
    tools = sorted(tools, key=lambda t: t["tool_id"])
    return [(f"b{i // size + 1:02d}", tools[i:i + size]) for i in range(0, len(tools), size)]


def valid_entries(parsed: dict, wanted: set[str]) -> tuple[dict[str, list[str]], list[str]]:
    """Return (tool_id -> examples for valid tools in `wanted`, problems)."""
    good: dict[str, list[str]] = {}
    seen: dict[str, int] = {}
    problems = []
    for item in parsed.get("tools", []) if isinstance(parsed, dict) else []:
        tid = item.get("tool_id")
        seen[tid] = seen.get(tid, 0) + 1
        if tid not in wanted:
            problems.append(f"unexpected tool_id {tid!r}")
            continue
        ex = item.get("examples")
        if (isinstance(ex, list) and len(ex) == N_EXAMPLES
                and all(isinstance(e, str) and e.strip() for e in ex)):
            good[tid] = [e.strip() for e in ex]
        else:
            problems.append(f"{tid}: bad examples {ex!r}")
    for tid, n in seen.items():
        if n > 1 and tid in wanted:
            problems.append(f"{tid}: returned {n} times (kept one)")
    return good, problems


def load_query_texts() -> set[str]:
    if not QUERIES.exists():
        return set()
    out = set()
    for line in QUERIES.read_text().splitlines():
        if line.strip():
            out.add(json.loads(line)["query"].strip().lower())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit-batches", type=int, default=None)
    args = ap.parse_args()

    instructions = (ROOT / PROMPT_FILE).read_text()
    tools = load_tools()
    batches = make_batches(tools)
    if args.limit_batches:
        batches = batches[:args.limit_batches]
    by_batch = {b: ts for b, ts in batches}
    prompts = [(b, build_prompt(instructions, ts)) for b, ts in batches]

    print(f"{len(tools)} tools -> {len(make_batches(tools))} batches of up to {BATCH_SIZE}"
          + (f" (running first {len(batches)})" if args.limit_batches else ""))
    if args.dry_run:
        gemini.run_batches(JOB, prompts, SCHEMA, MAX_OUTPUT_TOKENS, dry_run=True,
                           est_output_tokens=EST_OUTPUT_TOKENS)
        return 0

    res = gemini.run_batches(JOB, prompts, SCHEMA, MAX_OUTPUT_TOKENS)
    examples: dict[str, list[str]] = {}
    retry_prompts = []
    for b, ts in batches:
        if b not in res:
            continue
        wanted = {t["tool_id"] for t in ts}
        good, problems = valid_entries(res[b], wanted)
        for p in problems:
            print(f"  {b}: {p}")
        examples.update(good)
        missing = [t for t in ts if t["tool_id"] not in good]
        if missing:
            print(f"  {b}: {len(missing)} tools missing or invalid -> {b}-retry1")
            retry_prompts.append((f"{b}-retry1", build_prompt(instructions, missing)))
            by_batch[f"{b}-retry1"] = missing

    if retry_prompts and res.stopped is None:
        rres = gemini.run_batches(JOB, retry_prompts, SCHEMA, MAX_OUTPUT_TOKENS)
        for rb, _ in retry_prompts:
            if rb in rres:
                good, problems = valid_entries(rres[rb], {t["tool_id"] for t in by_batch[rb]})
                for p in problems:
                    print(f"  {rb}: {p}")
                examples.update(good)
        res.errors.update(rres.errors)
        res.stopped = res.stopped or rres.stopped

    # Leakage check: no example may equal a query (lowercase exact match).
    qtexts = load_query_texts()
    flagged = [(tid, e) for tid, exs in examples.items() for e in exs if e.lower() in qtexts]
    for tid, e in flagged:
        print(f"  FLAG: example equals a query: {tid}: {e!r}")

    # Write output in tool_id order, keeping created_at from the saved raw file time.
    now = gemini.now_iso()
    old = {}
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                old[r["tool_id"]] = r
    merged = dict(old)
    for tid, exs in examples.items():
        prev = old.get(tid)
        created = prev["created_at"] if prev and prev["examples"] == exs else now
        merged[tid] = {"tool_id": tid, "examples": exs, "model": gemini.MODEL_ID,
                       "prompt_file": PROMPT_FILE, "created_at": created}
    with OUT.open("w") as f:
        for tid in sorted(merged):
            f.write(json.dumps(merged[tid], ensure_ascii=False) + "\n")

    all_ids = {t["tool_id"] for t in tools}
    left = sorted(all_ids - set(merged))
    print(f"wrote {len(merged)} tools to {OUT.relative_to(ROOT)}; {len(left)} of {len(all_ids)} left")
    for b, exc in res.errors.items():
        print(f"  error {b}: {exc}")
    if res.stopped:
        print(f"STOPPED: {res.stopped}")
    print(gemini.cost_report())
    return 1 if res.stopped else 0


if __name__ == "__main__":
    sys.exit(main())
