import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import make_judging_packets as mjp  # noqa: E402
import merge_judgments as mj  # noqa: E402

TOOLS = [
    {"server_id": "io.github.a/pg", "server_name": "pg-a", "tool_name": "list_tables", "title": None,
     "description": "Lists all tables. Uses the catalog.",
     "input_schema": {"type": "object", "properties": {"schema": {"type": "string", "description": "Schema name"}}}},
    {"server_id": "io.github.b/pg", "server_name": "pg-b", "tool_name": "pg_query", "title": "Query",
     "description": "Runs a SQL query.", "input_schema": {"type": "object", "properties": {"sql": {"type": "string"}}}},
    {"server_id": "io.github.c/git", "server_name": "git-c", "tool_name": "git_log", "title": None,
     "description": "Shows the commit log.", "input_schema": {"type": "object"}},
    {"server_id": "io.github.c/git", "server_name": "git-c", "tool_name": "git_diff", "title": None,
     "description": None, "input_schema": None},
]
QUERIES = [
    {"query_id": "q01", "query": "List all tables", "narrative": "Wants table names.", "category": "postgres",
     "step_list": ["list the tables"], "steps": 1, "author": "user"},
    {"query_id": "q02", "query": "Show yesterday's commits, then diff them", "narrative": "Commits.",
     "category": "git", "step_list": ["list commits", "show the diff"], "steps": 2, "author": "claude"},
]
POOL = [
    {"query_id": "q01", "tool_id": "io.github.a/pg::list_tables", "found_by": ["bm25"]},
    {"query_id": "q01", "tool_id": "io.github.b/pg::pg_query", "found_by": ["dense", "hybrid"]},
    {"query_id": "q01", "tool_id": "io.github.c/git::git_log", "found_by": ["dense"]},
    {"query_id": "q02", "tool_id": "io.github.c/git::git_log", "found_by": ["bm25"]},
    {"query_id": "q02", "tool_id": "io.github.c/git::git_diff", "found_by": ["bm25"]},
]


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def fixture(tmp_path: Path, pool=POOL) -> dict[str, Path]:
    return {
        "queries": write_jsonl(tmp_path / "queries.jsonl", QUERIES),
        "pool": write_jsonl(tmp_path / "pool.jsonl", pool),
        "tools": write_jsonl(tmp_path / "tools.jsonl", TOOLS),
    }


def good_judgments() -> list[dict]:
    return [
        {"query_id": "q01", "tool_id": "io.github.a/pg::list_tables", "grade": 3, "groups": ["list-tables"],
         "steps": [1], "reason": "Lists tables.", "source": "pool"},
        {"query_id": "q01", "tool_id": "io.github.b/pg::pg_query", "grade": 2, "groups": ["list-tables"],
         "steps": [], "reason": "Needs SQL.", "source": "pool"},
        {"query_id": "q01", "tool_id": "io.github.c/git::git_log", "grade": 0, "groups": [],
         "steps": [], "reason": "Git, not Postgres.", "source": "pool"},
        {"query_id": "q02", "tool_id": "io.github.c/git::git_log", "grade": 3, "groups": ["commit-history"],
         "steps": [1], "reason": "Lists commits.", "source": "pool"},
        {"query_id": "q02", "tool_id": "io.github.c/git::git_diff", "grade": 3, "groups": ["show-diff"],
         "steps": [2], "reason": "Shows a diff.", "source": "pool"},
    ]


def write_parts(tmp_path: Path, rows: list[dict]) -> Path:
    parts = tmp_path / "parts"
    parts.mkdir()
    for qid in sorted({r["query_id"] for r in rows}):
        write_jsonl(parts / f"{qid}.jsonl", [r for r in rows if r["query_id"] == qid])
    return parts


def test_packets_have_no_rank_info(tmp_path):
    f = fixture(tmp_path)
    out = tmp_path / "packets"
    assert mjp.make_packets(f["queries"], f["pool"], f["tools"], out) == ["q01", "q02"]
    packet = json.loads((out / "q01.json").read_text())
    assert set(packet) == {"query_id", "query", "narrative", "step_list", "tools"}
    for t in packet["tools"]:
        assert set(t) == {"tool_id", "server_id", "server_name", "tool_name", "title", "description", "parameters"}
    md = (out / "q01.md").read_text()
    for word in ("found_by", "bm25", "dense", "hybrid", "rank", "score"):
        assert word not in json.dumps(packet)
        assert word not in md
    # text is copied exactly, and the appendix lists every tool
    lt = next(t for t in packet["tools"] if t["tool_name"] == "list_tables")
    assert lt["description"] == TOOLS[0]["description"]
    assert lt["parameters"] == [{"name": "schema", "description": "Schema name"}]
    assert "`io.github.a/pg::list_tables` [pooled] — Lists all tables." in md
    assert "`io.github.c/git::git_diff` — (no description)" in md


def test_packet_shuffle_is_deterministic(tmp_path):
    f = fixture(tmp_path)
    a = mjp.make_packets(f["queries"], f["pool"], f["tools"], tmp_path / "a")
    reversed_pool = write_jsonl(tmp_path / "pool_rev.jsonl", list(reversed(POOL)))
    b = mjp.make_packets(f["queries"], reversed_pool, f["tools"], tmp_path / "b")
    assert a == b
    for qid in a:
        assert (tmp_path / "a" / f"{qid}.json").read_text() == (tmp_path / "b" / f"{qid}.json").read_text()
        assert (tmp_path / "a" / f"{qid}.md").read_text() == (tmp_path / "b" / f"{qid}.md").read_text()
    ids = sorted(f"t{i:02d}" for i in range(30))
    assert mjp.shuffled(ids) == mjp.shuffled(list(reversed(ids)))
    assert mjp.shuffled(ids) != ids


def test_merge_accepts_good_judgments(tmp_path):
    f = fixture(tmp_path)
    rows, errors = mj.merge(write_parts(tmp_path, good_judgments()), f["pool"], f["tools"], f["queries"])
    assert errors == []
    assert len(rows) == 5


def test_merge_flags_missing_pair(tmp_path):
    f = fixture(tmp_path)
    rows = [r for r in good_judgments() if r["tool_id"] != "io.github.b/pg::pg_query"]
    _, errors = mj.merge(write_parts(tmp_path, rows), f["pool"], f["tools"], f["queries"])
    assert errors == ["q01 io.github.b/pg::pg_query: pool pair not graded"]


def test_merge_flags_grade3_without_steps(tmp_path):
    f = fixture(tmp_path)
    rows = good_judgments()
    rows[0]["steps"] = []
    _, errors = mj.merge(write_parts(tmp_path, rows), f["pool"], f["tools"], f["queries"])
    assert len(errors) == 1 and "grade 3 without steps" in errors[0]


def test_merge_flags_bad_judge_added_and_duplicates(tmp_path):
    f = fixture(tmp_path)
    rows = good_judgments() + [
        dict(good_judgments()[0]),  # duplicate pool pair
        {"query_id": "q02", "tool_id": "io.github.b/pg::pg_query", "grade": 1, "groups": [], "steps": [],
         "reason": "Not git.", "source": "judge_added"},
        {"query_id": "q02", "tool_id": "io.github.x/none::nope", "grade": 2, "groups": ["Bad Group"], "steps": [],
         "reason": "Made up.", "source": "judge_added"},
    ]
    _, errors = mj.merge(write_parts(tmp_path, rows), f["pool"], f["tools"], f["queries"])
    text = "\n".join(errors)
    assert "graded 2 times" in text
    assert "judge_added with grade 1" in text
    assert "tool_id not in tools.jsonl" in text
    assert "is not verb-object" in text
