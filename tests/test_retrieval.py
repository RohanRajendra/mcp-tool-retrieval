import math

import numpy as np
import pytest

from mcptr.bm25 import BM25Index, tokenize
from mcptr.data import load_tools, tool_text
from mcptr.fusion import rrf
from mcptr.runs import read_run, write_run


def test_tool_id_unique():
    tools = load_tools()
    ids = [t["tool_id"] for t in tools]
    assert len(ids) == len(set(ids))
    assert all(t["tool_id"] == f"{t['server_id']}::{t['tool_name']}" for t in tools)


def test_tool_text_keeps_description():
    tools = load_tools()
    tool = next(
        t for t in tools
        if t["server_id"] == "modelcontextprotocol/servers/filesystem" and t["tool_name"] == "read_text_file"
    )
    text = tool_text(tool)
    assert tool["description"] in text
    assert text.startswith("read_text_file\nread text file\n")
    for name, spec in tool["input_schema"]["properties"].items():
        assert f"{name}: {spec.get('description', '')}".rstrip() in text


def test_tool_text_is_deterministic():
    tools = load_tools()
    assert [tool_text(t) for t in tools[:20]] == [tool_text(t) for t in tools[:20]]


def test_tokenize_splits_snake_and_camel():
    assert tokenize("git_create_branch listPullRequests") == ["git", "create", "branch", "list", "pull", "requests"]


def test_tokenize_drops_stopwords():
    assert tokenize("Show me the commits on this repo") == ["show", "commits", "repo"]


def test_bm25_ranks_exact_match_first():
    docs = {
        "a": "read a file from disk",
        "b": "create a git branch and push the branch",
        "c": "list database tables",
    }
    idx = BM25Index(docs)
    res = idx.search("create branch")
    assert res[0][0] == "b"
    assert len(res) == 3
    assert len(idx.search("create branch", k=2)) == 2


def test_bm25_ties_break_by_id():
    idx = BM25Index({"z": "alpha", "m": "alpha", "a": "beta"})
    res = idx.search("gamma")
    assert [d for d, _ in res] == ["a", "m", "z"]


def test_rrf_hand_case():
    res = rrf([["a", "b"], ["b", "c"]], k=60)
    assert [d for d, _ in res] == ["b", "a", "c"]
    assert math.isclose(res[0][1], 1 / 61 + 1 / 62)
    assert math.isclose(res[1][1], 1 / 61)
    assert math.isclose(res[2][1], 1 / 62)


def test_rrf_tie_breaks_by_id():
    res = rrf([["c"], ["a"]])
    assert [d for d, _ in res] == ["a", "c"]
    assert math.isclose(res[0][1], 1 / 61) and math.isclose(res[1][1], 1 / 61)


def test_run_roundtrip(tmp_path):
    results = {
        "q01": [("s::x", 3.0), ("s::y", 2.5), ("s::z", 1.0)],
        "q02": [("s::y", 0.9), ("s::x", 0.1)],
    }
    path = tmp_path / "r.tsv"
    write_run(path, results, depth=50)
    assert path.read_text().splitlines()[0] == "query_id\ttool_id\trank\tscore"
    back = read_run(path)
    assert {q: [d for d, _ in v] for q, v in back.items()} == {q: [d for d, _ in v] for q, v in results.items()}
    write_run(path, results, depth=2)
    assert len(read_run(path)["q01"]) == 2


def test_dense_search_order():
    from mcptr.dense import dense_search

    mat = np.array([[1, 0], [0, 1], [1, 0]], dtype=np.float32)
    res = dense_search(np.array([1, 0], dtype=np.float32), mat, ["c", "b", "a"])
    assert [d for d, _ in res] == ["a", "c", "b"]


def _model_cached() -> bool:
    try:
        from huggingface_hub import try_to_load_from_cache

        from mcptr.dense import MODEL_NAME

        return isinstance(try_to_load_from_cache(MODEL_NAME, "config.json"), str)
    except Exception:
        return False


@pytest.mark.skipif(not _model_cached(), reason="bge model not downloaded")
def test_dense_encoder_smoke():
    from mcptr.dense import DenseEncoder

    enc = DenseEncoder()
    vecs = enc.encode_docs(["read a file", "create a branch"])
    assert vecs.shape == (2, 1024)
    assert vecs.dtype == np.float32
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-4)
