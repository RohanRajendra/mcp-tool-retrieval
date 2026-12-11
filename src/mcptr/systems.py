"""Retrieval systems. Each takes a Context and returns {query_id: [(tool_id, score), ...]} (full ranking)."""
from __future__ import annotations

from typing import Callable

import numpy as np

from mcptr.bm25 import BM25Index
from mcptr.data import load_queries, load_tools, tool_text
from mcptr.dense import DenseEncoder, dense_search, embed_cached
from mcptr.fusion import rrf

Results = dict[str, list[tuple[str, float]]]


class Context:
    def __init__(
        self,
        tools: list[dict] | None = None,
        queries: list[dict] | None = None,
        encoder: DenseEncoder | None = None,
    ):
        self.tools = tools if tools is not None else load_tools()
        self.queries = queries if queries is not None else load_queries()
        self.tool_ids = [t["tool_id"] for t in self.tools]
        self.tool_texts = [tool_text(t) for t in self.tools]
        self._encoder = encoder
        self._bm25: BM25Index | None = None
        self._doc_matrix: np.ndarray | None = None
        self._qvec_cache: dict[str, np.ndarray] = {}

    @property
    def encoder(self) -> DenseEncoder:
        if self._encoder is None:
            self._encoder = DenseEncoder()
        return self._encoder

    def bm25_index(self) -> BM25Index:
        if self._bm25 is None:
            self._bm25 = BM25Index(dict(zip(self.tool_ids, self.tool_texts)))
        return self._bm25

    def doc_matrix(self) -> np.ndarray:
        if self._doc_matrix is None:
            self._doc_matrix = embed_cached(self.encoder, "doc", self.tool_ids, self.tool_texts)
        return self._doc_matrix

    def query_vecs(self, texts: list[str]) -> np.ndarray:
        """Encode many query texts at once (cached on disk and in memory)."""
        missing = [t for t in dict.fromkeys(texts) if t not in self._qvec_cache]
        if missing:
            mat = embed_cached(self.encoder, "query", missing, missing)
            for t, v in zip(missing, mat):
                self._qvec_cache[t] = v
        return np.stack([self._qvec_cache[t] for t in texts]) if texts else np.zeros((0, 0), np.float32)

    def query_vec(self, text: str) -> np.ndarray:
        return self.query_vecs([text])[0]


def run_bm25(ctx: Context) -> Results:
    idx = ctx.bm25_index()
    return {q["query_id"]: idx.search(q["query"]) for q in ctx.queries}


def run_dense(ctx: Context) -> Results:
    mat = ctx.doc_matrix()
    vecs = ctx.query_vecs([q["query"] for q in ctx.queries])
    return {q["query_id"]: dense_search(v, mat, ctx.tool_ids) for q, v in zip(ctx.queries, vecs)}


def run_hybrid(ctx: Context) -> Results:
    bm = run_bm25(ctx)
    de = run_dense(ctx)
    out: Results = {}
    for q in ctx.queries:
        qid = q["query_id"]
        out[qid] = rrf([[d for d, _ in bm[qid]], [d for d, _ in de[qid]]], k=60)
    return out


SYSTEMS: dict[str, Callable[[Context], Results]] = {
    "bm25": run_bm25,
    "dense": run_dense,
    "hybrid": run_hybrid,
}

try:
    from mcptr.agent_systems import AGENT_SYSTEMS  # written by 0D

    SYSTEMS.update(AGENT_SYSTEMS)
except ImportError:
    pass
