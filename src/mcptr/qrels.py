"""Load relevance judgments (Claude or Gemini JSONL) into a nested dict."""
from __future__ import annotations

import json
from pathlib import Path

Judgments = dict[str, dict[str, dict]]


def load_judgments(path: Path) -> Judgments:
    """qid -> tool_id -> {grade, groups, steps}. Gemini lines have no groups or
    steps; they get []. A repeated (qid, tool_id) pair is an error."""
    out: Judgments = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            qid, tid = r["query_id"], r["tool_id"]
            per_q = out.setdefault(qid, {})
            if tid in per_q:
                raise ValueError(f"{path}:{n}: duplicate judgment for {qid} {tid}")
            per_q[tid] = {
                "grade": int(r["grade"]),
                "groups": list(r.get("groups") or []),
                "steps": [int(s) for s in (r.get("steps") or [])],
            }
    return out


def grades(j: Judgments, qid: str) -> dict[str, int]:
    return {t: v["grade"] for t, v in j.get(qid, {}).items()}


def groups(j: Judgments, qid: str) -> dict[str, list[str]]:
    return {t: v["groups"] for t, v in j.get(qid, {}).items()}


def tool_steps(j: Judgments, qid: str) -> dict[str, list[int]]:
    return {t: v["steps"] for t, v in j.get(qid, {}).items()}
