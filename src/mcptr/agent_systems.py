"""Agent-style systems: query rewriting (A), tool expansion (B), and both.

- hybrid_rw:    RRF over bm25 and dense lists for the query and each Gemini step query
                (Re-Invoke intent extraction, Toolshed, MCP-Zero).
- hybrid_ex:    BM25 over tool text + 5 Gemini example requests; dense = best match over
                the tool text and each example (Re-Invoke expansion, Tool2Vec, ScaleMCP).
- hybrid_rw_ex: both.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from mcptr.bm25 import BM25Index
from mcptr.data import ROOT
from mcptr.dense import dense_search, embed_cached
from mcptr.fusion import rrf

Results = dict[str, list[tuple[str, float]]]

EXPANSIONS_PATH = ROOT / "data" / "expansions.jsonl"
REWRITES_PATH = ROOT / "data" / "rewrites.jsonl"


def _read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_expansions(path: Path = EXPANSIONS_PATH) -> dict[str, list[str]]:
    return {r["tool_id"]: list(r["examples"]) for r in _read_jsonl(Path(path))}


def load_rewrites(path: Path = REWRITES_PATH) -> dict[str, list[str]]:
    return {r["query_id"]: list(r["step_queries"]) for r in _read_jsonl(Path(path))}


def multiview_search(q_vec: np.ndarray, view_matrix: np.ndarray, view_owner: list[str],
                     k: int | None = None) -> list[tuple[str, float]]:
    """A tool's score is the max cosine over its views. Sorted desc, ties by id asc."""
    scores = view_matrix @ np.asarray(q_vec, dtype=np.float32).reshape(-1)
    best: dict[str, float] = {}
    for owner, s in zip(view_owner, scores):
        s = float(s)
        if owner not in best or s > best[owner]:
            best[owner] = s
    pairs = sorted(best.items(), key=lambda p: (-p[1], p[0]))
    return pairs if k is None else pairs[:k]


# ---- inputs, cached on the Context (tests may set ctx.rewrites / ctx.expansions) ----

def _rewrites(ctx) -> dict[str, list[str]]:
    if getattr(ctx, "rewrites", None) is None:
        ctx.rewrites = load_rewrites()
    return ctx.rewrites


def _expansions(ctx) -> dict[str, list[str]]:
    if getattr(ctx, "expansions", None) is None:
        ctx.expansions = load_expansions()
        missing = [t for t in ctx.tool_ids if t not in ctx.expansions]
        if missing:
            raise ValueError(f"{len(missing)} tools have no expansion, e.g. {missing[:3]}")
    return ctx.expansions


def _bm25_ex(ctx) -> BM25Index:
    if getattr(ctx, "_bm25_ex", None) is None:
        ex = _expansions(ctx)
        docs = {tid: text + "\n" + "\n".join(ex[tid])
                for tid, text in zip(ctx.tool_ids, ctx.tool_texts)}
        ctx._bm25_ex = BM25Index(docs)
    return ctx._bm25_ex


def _views(ctx) -> tuple[np.ndarray, list[str]]:
    if getattr(ctx, "_mv", None) is None:
        ex = _expansions(ctx)
        owners, texts = [], []
        for tid, text in zip(ctx.tool_ids, ctx.tool_texts):
            for view in [text] + ex[tid]:
                owners.append(tid)
                texts.append(view)
        view_ids = [f"{o}#{i}" for i, o in enumerate(owners)]
        ctx._mv = (embed_cached(ctx.encoder, "doc", view_ids, texts), owners)
    return ctx._mv


# ---- per-text rankers ----

def _ids(ranking: list[tuple[str, float]]) -> list[str]:
    return [d for d, _ in ranking]


def _plain_rankers(ctx):
    idx = ctx.bm25_index()
    mat = ctx.doc_matrix()
    return (lambda t: _ids(idx.search(t)),
            lambda v: _ids(dense_search(v, mat, ctx.tool_ids)))


def _ex_rankers(ctx):
    idx = _bm25_ex(ctx)
    mat, owners = _views(ctx)
    return (lambda t: _ids(idx.search(t)),
            lambda v: _ids(multiview_search(v, mat, owners)))


def _fused(ctx, bm25_fn, dense_fn, use_rewrites: bool) -> Results:
    rw = _rewrites(ctx) if use_rewrites else {}
    per_query = []
    for q in ctx.queries:
        texts = [q["query"]] + (list(rw.get(q["query_id"], [])) if use_rewrites else [])
        per_query.append((q["query_id"], texts))
    all_texts = [t for _, ts in per_query for t in ts]
    ctx.query_vecs(all_texts)  # encode everything in one batch
    out: Results = {}
    for qid, texts in per_query:
        vecs = ctx.query_vecs(texts)
        lists = [bm25_fn(t) for t in texts] + [dense_fn(v) for v in vecs]
        out[qid] = rrf(lists, k=60)
    return out


def run_hybrid_rw(ctx) -> Results:
    if any(q["query_id"] not in _rewrites(ctx) for q in ctx.queries):
        missing = [q["query_id"] for q in ctx.queries if q["query_id"] not in ctx.rewrites]
        raise ValueError(f"no rewrites for {missing}")
    return _fused(ctx, *_plain_rankers(ctx), use_rewrites=True)


def run_hybrid_ex(ctx) -> Results:
    return _fused(ctx, *_ex_rankers(ctx), use_rewrites=False)


def run_hybrid_rw_ex(ctx) -> Results:
    if any(q["query_id"] not in _rewrites(ctx) for q in ctx.queries):
        missing = [q["query_id"] for q in ctx.queries if q["query_id"] not in ctx.rewrites]
        raise ValueError(f"no rewrites for {missing}")
    return _fused(ctx, *_ex_rankers(ctx), use_rewrites=True)


AGENT_SYSTEMS = {
    "hybrid_rw": run_hybrid_rw,
    "hybrid_ex": run_hybrid_ex,
    "hybrid_rw_ex": run_hybrid_rw_ex,
}
