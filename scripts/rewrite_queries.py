"""Query rewriting: Gemini splits each request into one short tool request per step.

The rewriter sees only query_id and query text: no narrative, no step_list, no tool names.

Usage:
  .venv/bin/python scripts/rewrite_queries.py --dry-run
  .venv/bin/python scripts/rewrite_queries.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr import gemini  # noqa: E402
from mcptr.data import load_queries  # noqa: E402

JOB = "rewrite_queries"
PROMPT_FILE = "prompts/rewrite_queries.md"
OUT = ROOT / "data" / "rewrites.jsonl"
MAX_OUTPUT_TOKENS = 4000
EST_OUTPUT_TOKENS = 2500
MAX_STEPS = 5

SCHEMA = {
    "type": "object",
    "properties": {
        "queries": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "query_id": {"type": "string"},
                    "step_queries": {"type": "array", "items": {"type": "string"},
                                     "minItems": 1, "maxItems": MAX_STEPS},
                },
                "required": ["query_id", "step_queries"],
            },
        }
    },
    "required": ["queries"],
}


def build_prompt(instructions: str, queries: list[dict]) -> str:
    lines = [json.dumps({"query_id": q["query_id"], "query": q["query"]}, ensure_ascii=False)
             for q in queries]
    return instructions.rstrip() + "\n\n" + "\n".join(lines) + "\n"


def validate(parsed: dict, wanted: set[str]) -> tuple[dict[str, list[str]], list[str]]:
    good: dict[str, list[str]] = {}
    problems = []
    for item in parsed.get("queries", []):
        qid = item.get("query_id")
        steps = item.get("step_queries")
        if qid not in wanted:
            problems.append(f"unexpected query_id {qid!r}")
        elif qid in good:
            problems.append(f"{qid}: returned twice (kept first)")
        elif (isinstance(steps, list) and 1 <= len(steps) <= MAX_STEPS
              and all(isinstance(s, str) and s.strip() for s in steps)):
            good[qid] = [s.strip() for s in steps]
        else:
            problems.append(f"{qid}: bad step_queries {steps!r}")
    return good, problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--split", type=int, default=1,
                    help="number of batches (use 2 only if one batch's output is cut off)")
    args = ap.parse_args()

    instructions = (ROOT / PROMPT_FILE).read_text()
    queries = load_queries()
    n = len(queries)
    size = -(-n // args.split)
    chunks = [queries[i:i + size] for i in range(0, n, size)]
    # batch_id carries a hash of the prompt, so edited queries never reuse a stale saved answer
    batches = []
    for i, c in enumerate(chunks):
        prompt = build_prompt(instructions, c)
        name = "all" if args.split == 1 else f"part{i + 1}"
        batches.append((f"{name}-{hashlib.sha1(prompt.encode()).hexdigest()[:8]}", prompt))
    print(f"{n} queries -> {len(batches)} request(s)")
    if args.dry_run:
        gemini.run_batches(JOB, batches, SCHEMA, MAX_OUTPUT_TOKENS, dry_run=True,
                           est_output_tokens=EST_OUTPUT_TOKENS)
        return 0

    res = gemini.run_batches(JOB, batches, SCHEMA, MAX_OUTPUT_TOKENS)
    wanted = {q["query_id"] for q in queries}
    rewrites: dict[str, list[str]] = {}
    for b, _ in batches:
        if b in res:
            good, problems = validate(res[b], wanted)
            for p in problems:
                print(f"  {b}: {p}")
            rewrites.update(good)

    now = gemini.now_iso()
    with OUT.open("w") as f:
        for q in queries:
            if q["query_id"] in rewrites:
                f.write(json.dumps({"query_id": q["query_id"], "step_queries": rewrites[q["query_id"]],
                                    "model": gemini.MODEL_ID, "prompt_file": PROMPT_FILE,
                                    "created_at": now}, ensure_ascii=False) + "\n")
    left = [q["query_id"] for q in queries if q["query_id"] not in rewrites]
    print(f"wrote {len(rewrites)} of {n} queries to {OUT.relative_to(ROOT)}; missing: {left or 'none'}")
    for b, exc in res.errors.items():
        print(f"  error {b}: {exc}")
    if res.stopped:
        print(f"STOPPED: {res.stopped}")
    print(gemini.cost_report())
    return 1 if (res.stopped or left) else 0


if __name__ == "__main__":
    sys.exit(main())
