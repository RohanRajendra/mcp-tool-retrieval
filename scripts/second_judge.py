"""Second judge: Gemini grades every pooled query-tool pair (grade contract B+3).

Input:  data/judging/packets/<query_id>.json (Lane A). No Claude grades, ranks or found_by.
Prompt: prompts/judge_rubric.md (verbatim) + prompts/judge_output_gemini.md + the packet.
Output: data/judgments/gemini.jsonl

Usage:
  .venv/bin/python scripts/second_judge.py --dry-run
  .venv/bin/python scripts/second_judge.py --limit-batches 1
  .venv/bin/python scripts/second_judge.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr import gemini  # noqa: E402

JOB = "second_judge"
RUBRIC_FILE = "prompts/judge_rubric.md"
OUTPUT_FILE = "prompts/judge_output_gemini.md"
PROMPT_FILE = f"{RUBRIC_FILE} + {OUTPUT_FILE}"
PACKETS_DIR = ROOT / "data" / "judging" / "packets"
OUT = ROOT / "data" / "judgments" / "gemini.jsonl"
MAX_OUTPUT_TOKENS = 6000
EST_OUTPUT_TOKENS = 3000
SPLIT_OVER = 60

SCHEMA = {
    "type": "object",
    "properties": {
        "judgments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tool_id": {"type": "string"},
                    "grade": {"type": "integer", "minimum": 0, "maximum": 3},
                    "reason": {"type": "string"},
                },
                "required": ["tool_id", "grade", "reason"],
            },
        }
    },
    "required": ["judgments"],
}


def tool_block(t: dict) -> str:
    lines = [f"### `{t['tool_id']}`",
             f"- Server: {t.get('server_name') or ''}",
             f"- Name: {t['tool_name']}"]
    if t.get("title"):
        lines.append(f"- Title: {t['title']}")
    lines.append(f"- Description: {t.get('description') or ''}")
    params = t.get("parameters") or []
    if params:
        lines.append("- Parameters:")
        for p in params:
            desc = p.get("description") or ""
            lines.append(f"  - {p['name']}: {desc}" if desc else f"  - {p['name']}")
    return "\n".join(lines)


def build_prompt(rubric: str, output: str, packet: dict, tools: list[dict]) -> str:
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(packet.get("step_list") or [], start=1))
    parts = [
        rubric.rstrip(),
        output.rstrip(),
        "## Request",
        f"Query: {packet['query']}",
        f"Narrative: {packet.get('narrative') or ''}",
        "Steps:\n" + steps,
        f"## Tools ({len(tools)})",
        "\n\n".join(tool_block(t) for t in tools),
    ]
    return "\n\n".join(parts) + "\n"


def load_packets(packets_dir: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(Path(packets_dir).glob("*.json"))]


def split_tools(qid: str, tools: list[dict]) -> list[tuple[str, list[dict]]]:
    if len(tools) <= SPLIT_OVER:
        return [(qid, tools)]
    half = -(-len(tools) // 2)
    return [(qid, tools[:half]), (f"{qid}-part2", tools[half:])]


def validate(parsed: dict, wanted: set[str]) -> tuple[dict[str, dict], list[str]]:
    good: dict[str, dict] = {}
    problems = []
    for item in parsed.get("judgments", []) if isinstance(parsed, dict) else []:
        tid = item.get("tool_id")
        g = item.get("grade")
        if tid not in wanted:
            problems.append(f"unexpected tool_id {tid!r}")
        elif tid in good:
            problems.append(f"{tid}: graded twice (kept first)")
        elif isinstance(g, int) and not isinstance(g, bool) and 0 <= g <= 3:
            good[tid] = {"grade": g, "reason": str(item.get("reason") or "").strip()}
        else:
            problems.append(f"{tid}: bad grade {g!r}")
    return good, problems


def run(packets_dir: Path = PACKETS_DIR, out_path: Path = OUT, dry_run: bool = False,
        limit_batches: int | None = None) -> int:
    rubric = (ROOT / RUBRIC_FILE).read_text()
    output = (ROOT / OUTPUT_FILE).read_text()
    packets = load_packets(packets_dir)
    if not packets:
        print(f"no packets in {packets_dir}")
        return 1

    batch_tools: dict[str, list[dict]] = {}
    batch_query: dict[str, dict] = {}
    for pk in packets:
        for bid, ts in split_tools(pk["query_id"], pk["tools"]):
            batch_tools[bid] = ts
            batch_query[bid] = pk
    bids = list(batch_tools)
    total_pairs = sum(len(pk["tools"]) for pk in packets)
    print(f"{len(packets)} queries, {total_pairs} pairs -> {len(bids)} requests")
    if limit_batches:
        bids = bids[:limit_batches]
        print(f"(running first {len(bids)}: {', '.join(bids)})")
    prompts = [(b, build_prompt(rubric, output, batch_query[b], batch_tools[b])) for b in bids]

    if dry_run:
        gemini.run_batches(JOB, prompts, SCHEMA, MAX_OUTPUT_TOKENS, dry_run=True,
                           est_output_tokens=EST_OUTPUT_TOKENS)
        return 0

    res = gemini.run_batches(JOB, prompts, SCHEMA, MAX_OUTPUT_TOKENS)
    grades: dict[tuple[str, str], dict] = {}

    def absorb(bid: str, parsed: dict, tools: list[dict]) -> list[dict]:
        good, problems = validate(parsed, {t["tool_id"] for t in tools})
        for p in problems:
            print(f"  {bid}: {p}")
        qid = batch_query[bid.split("-retry1")[0]]["query_id"]
        for tid, g in good.items():
            grades[(qid, tid)] = g
        return [t for t in tools if t["tool_id"] not in good]

    retry = []
    for b in bids:
        if b in res:
            missing = absorb(b, res[b], batch_tools[b])
            if missing:
                rb = f"{b}-retry1"
                print(f"  {b}: {len(missing)} tools missing -> {rb}")
                batch_tools[rb] = missing
                batch_query[rb] = batch_query[b]
                retry.append((rb, build_prompt(rubric, output, batch_query[b], missing)))
    if retry and res.stopped is None:
        rres = gemini.run_batches(JOB, retry, SCHEMA, MAX_OUTPUT_TOKENS)
        for rb, _ in retry:
            if rb in rres:
                left = absorb(rb, rres[rb], batch_tools[rb])
                if left:
                    print(f"  {rb}: still missing {len(left)} tools (no more retries)")
        res.errors.update(rres.errors)
        res.stopped = res.stopped or rres.stopped

    # Write all graded pairs, in packet order.
    now = gemini.now_iso()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out_path.open("w") as f:
        for pk in packets:
            for t in pk["tools"]:
                g = grades.get((pk["query_id"], t["tool_id"]))
                if g is None:
                    continue
                f.write(json.dumps({
                    "query_id": pk["query_id"], "tool_id": t["tool_id"], "grade": g["grade"],
                    "reason": g["reason"], "model": gemini.MODEL_ID, "prompt_file": PROMPT_FILE,
                    "created_at": now}, ensure_ascii=False) + "\n")
                n += 1

    counts = {k: 0 for k in range(4)}
    for g in grades.values():
        counts[g["grade"]] += 1
    wanted_pairs = sum(len(batch_tools[b]) for b in bids)
    print(f"wrote {n} pairs to {out_path}; {wanted_pairs - n} of {wanted_pairs} pairs in this run ungraded")
    print(f"grade counts: {counts}")
    for b, exc in res.errors.items():
        print(f"  error {b}: {exc}")
    if res.stopped:
        print(f"STOPPED: {res.stopped}")
    print(gemini.cost_report())
    return 1 if res.stopped else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit-batches", type=int, default=None)
    ap.add_argument("--packets-dir", type=Path, default=PACKETS_DIR)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    return run(args.packets_dir, args.out, args.dry_run, args.limit_batches)


if __name__ == "__main__":
    sys.exit(main())
