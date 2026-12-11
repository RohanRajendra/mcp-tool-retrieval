"""Tests for the Gemini second judge. No network: generate_json is replaced."""
import importlib.util
import json
from pathlib import Path

import pytest

from mcptr import gemini

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("second_judge", ROOT / "scripts" / "second_judge.py")
second_judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(second_judge)


def make_packet(qid, n):
    return {
        "query_id": qid, "query": "list my tables", "narrative": "Tools that list tables.",
        "step_list": ["list the tables"],
        "tools": [{"tool_id": f"s::t{i}", "server_id": "s", "server_name": "S", "tool_name": f"t{i}",
                   "title": None, "description": f"tool {i}",
                   "parameters": [{"name": "x", "description": "an x"}]} for i in range(n)],
    }


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(gemini, "RAW_DIR", tmp_path / "llm_raw")
    monkeypatch.setattr(gemini, "LEDGER", tmp_path / "llm_raw" / "usage.jsonl")
    pk_dir = tmp_path / "packets"
    pk_dir.mkdir()
    return tmp_path, pk_dir


def test_writes_one_line_per_pair(env, monkeypatch):
    tmp, pk_dir = env
    for qid, n in [("q01", 3), ("q02", 4)]:
        (pk_dir / f"{qid}.json").write_text(json.dumps(make_packet(qid, n)))
    calls = []

    def fake(job, batch_id, prompt, schema, *, max_output_tokens, dry_run=False):
        calls.append(batch_id)
        ids = [line.strip("#` ") for line in prompt.splitlines() if line.startswith("### `")]
        return {"judgments": [{"tool_id": t, "grade": 2, "reason": "ok"} for t in ids]}

    monkeypatch.setattr(gemini, "generate_json", fake)
    out = tmp / "gemini.jsonl"
    assert second_judge.main(["--packets-dir", str(pk_dir), "--out", str(out)]) == 0
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(rows) == 7
    assert sorted(calls) == ["q01", "q02"]
    assert set(rows[0]) == {"query_id", "tool_id", "grade", "reason", "model", "prompt_file", "created_at"}


def test_missing_tool_triggers_one_retry(env, monkeypatch):
    tmp, pk_dir = env
    (pk_dir / "q01.json").write_text(json.dumps(make_packet("q01", 3)))
    calls = []

    def fake(job, batch_id, prompt, schema, *, max_output_tokens, dry_run=False):
        calls.append(batch_id)
        ids = [line.strip("#` ") for line in prompt.splitlines() if line.startswith("### `")]
        if batch_id == "q01":
            ids = ids[:-1]  # drop one tool
        return {"judgments": [{"tool_id": t, "grade": 1, "reason": "r"} for t in ids]}

    monkeypatch.setattr(gemini, "generate_json", fake)
    out = tmp / "gemini.jsonl"
    second_judge.main(["--packets-dir", str(pk_dir), "--out", str(out)])
    assert calls == ["q01", "q01-retry1"]
    assert len(out.read_text().splitlines()) == 3


def test_prompt_has_no_rank_info_and_splits_large_pools():
    pk = make_packet("q07", 61)
    batches = second_judge.split_tools("q07", pk["tools"])
    assert [b for b, _ in batches] == ["q07", "q07-part2"]
    assert sum(len(ts) for _, ts in batches) == 61
    prompt = second_judge.build_prompt("RUBRIC", "OUTPUT", pk, pk["tools"][:2])
    for word in ("found_by", "rank", "score", "claude"):
        assert word not in prompt.lower()
    assert "1. list the tables" in prompt
