"""Tests for the agent-style systems. No model download: a fake encoder."""
import hashlib

import numpy as np
import pytest

from mcptr import dense
from mcptr.agent_systems import multiview_search, run_hybrid_ex, run_hybrid_rw
from mcptr.systems import Context, run_hybrid


class FakeEncoder:
    model_name = "fake/encoder"

    def _vec(self, text):
        rng = np.random.default_rng(int(hashlib.sha1(text.encode()).hexdigest()[:8], 16))
        v = rng.normal(size=16).astype(np.float32)
        return v / np.linalg.norm(v)

    def encode_docs(self, texts):
        return np.stack([self._vec(t) for t in texts])

    def encode_queries(self, texts):
        return np.stack([self._vec("q: " + t) for t in texts])


TOOLS = [
    {"tool_id": "s::read_file", "tool_name": "read_file", "description": "Read a file from disk."},
    {"tool_id": "s::list_dir", "tool_name": "list_dir", "description": "List a directory."},
    {"tool_id": "g::git_commit", "tool_name": "git_commit", "description": "Record changes in git."},
    {"tool_id": "p::query", "tool_name": "query", "description": "Run a SQL query on Postgres."},
]
QUERIES = [
    {"query_id": "q01", "query": "read the config file"},
    {"query_id": "q02", "query": "commit my changes and list the tables"},
]


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    monkeypatch.setattr(dense, "CACHE_DIR", tmp_path / "emb")
    return Context(tools=[dict(t) for t in TOOLS], queries=QUERIES, encoder=FakeEncoder())


def test_multiview_takes_max():
    q = np.array([1.0, 0.0], dtype=np.float32)
    views = np.array([
        [0.0, 1.0],   # a: text view, orthogonal
        [1.0, 0.0],   # a: example view, perfect match
        [0.7, 0.7],   # b
        [0.6, 0.8],   # b
    ], dtype=np.float32)
    owners = ["a", "a", "b", "b"]
    out = multiview_search(q, views, owners)
    assert out[0] == ("a", pytest.approx(1.0))
    assert [t for t, _ in out] == ["a", "b"]
    assert out[1][1] == pytest.approx(0.7)
    assert multiview_search(q, views, owners, k=1) == [("a", pytest.approx(1.0))]


def test_rw_with_no_steps_equals_hybrid(ctx):
    ctx.rewrites = {q["query_id"]: [] for q in QUERIES}
    assert run_hybrid_rw(ctx) == run_hybrid(ctx)


def test_rw_uses_step_queries(ctx):
    ctx.rewrites = {"q01": [], "q02": ["commit staged changes", "list database tables"]}
    rw = run_hybrid_rw(ctx)
    assert rw["q01"] == run_hybrid(ctx)["q01"]
    assert rw["q02"] != run_hybrid(ctx)["q02"]


def test_ex_covers_every_tool(ctx):
    ctx.expansions = {t["tool_id"]: [f"example {i} for {t['tool_name']}" for i in range(5)]
                      for t in TOOLS}
    out = run_hybrid_ex(ctx)
    assert set(out) == {"q01", "q02"}
    assert sorted(t for t, _ in out["q01"]) == sorted(t["tool_id"] for t in TOOLS)
