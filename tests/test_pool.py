import json

import pytest

from mcptr.data import ROOT
from mcptr.runs import read_run
from scripts.build_pool import POOL_DEPTH, build_pool

POOL_PATH = ROOT / "data" / "pool.jsonl"


def test_build_pool_toy():
    runs = {
        "bm25": {"q01": [("a", 3.0), ("b", 2.0), ("c", 1.0)]},
        "hybrid": {"q01": [("b", 0.1), ("d", 0.05)]},
    }
    pool = build_pool(runs, {"bm25": 2, "hybrid": 2})
    assert [(p["query_id"], p["tool_id"], p["found_by"]) for p in pool] == [
        ("q01", "a", ["bm25"]),
        ("q01", "b", ["bm25", "hybrid"]),
        ("q01", "d", ["hybrid"]),
    ]


@pytest.mark.skipif(not POOL_PATH.exists(), reason="data/pool.jsonl not built yet")
def test_pool_covers_every_top_k():
    with open(POOL_PATH, encoding="utf-8") as f:
        pairs = {(r["query_id"], r["tool_id"]) for r in map(json.loads, f)}
    for system, depth in POOL_DEPTH.items():
        run = read_run(ROOT / "runs" / f"{system}.tsv")
        assert run, f"{system} run is empty"
        for qid, ranked in run.items():
            for tid, _ in ranked[:depth]:
                assert (qid, tid) in pairs, f"{system} {qid} {tid} not in pool"
