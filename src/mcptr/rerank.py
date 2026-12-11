"""Duplicate-aware reranker: maximal marginal relevance (MMR) over a base
system's top 30, with lambda picked by k-fold cross-validation.

Similarity comes only from bge embeddings of each tool's own text (name,
description, schema). It never uses group labels or Gemini expansions."""
from __future__ import annotations

import random
from typing import Callable

import numpy as np

from mcptr.metrics import alpha_ndcg_at_k, ndcg_at_k
from mcptr.qrels import Judgments, grades as q_grades, groups as q_groups

DEPTH = 30
DEFAULT_GRID = tuple(i / 10 for i in range(11))


def mmr_rerank(candidates: list[tuple[str, float]], sim: Callable[[str, str], float], lam: float) -> list[str]:
    """Rerank all candidates. Scores are min-max normalized to [0, 1] (all 1.0
    if they are equal). At each step pick the argmax of
    lam * rel - (1 - lam) * max_sim_to_picked (0 for the first pick); ties go
    to the earlier original rank."""
    if not candidates:
        return []
    ids = [t for t, _ in candidates]
    scores = np.array([s for _, s in candidates], dtype=float)
    lo, hi = scores.min(), scores.max()
    rel = (scores - lo) / (hi - lo) if hi > lo else np.ones_like(scores)

    max_sim = np.zeros(len(ids))
    left = list(range(len(ids)))
    out: list[str] = []
    while left:
        best = max(left, key=lambda i: (lam * rel[i] - (1 - lam) * max_sim[i], -i))
        out.append(ids[best])
        left.remove(best)
        for i in left:
            s = sim(ids[i], ids[best])
            if s > max_sim[i]:
                max_sim[i] = s
    return out


def embedding_sim(tool_ids: list[str], matrix: np.ndarray) -> Callable[[str, str], float]:
    """Cosine similarity between rows of `matrix` (one row per tool_id)."""
    m = np.asarray(matrix, dtype=np.float64)
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    m = m / norms
    index = {t: i for i, t in enumerate(tool_ids)}
    if len(index) != len(tool_ids) or len(tool_ids) != len(m):
        raise ValueError("tool_ids must be unique and match the matrix rows")

    def sim(a: str, b: str) -> float:
        return float(m[index[a]] @ m[index[b]])

    return sim


def _objective(name: str, ranked: list[str], j: Judgments, qid: str) -> float:
    if name == "alpha_ndcg@10":
        return alpha_ndcg_at_k(ranked, q_grades(j, qid), q_groups(j, qid), k=10)
    if name == "ndcg@10":
        return ndcg_at_k(ranked, q_grades(j, qid), k=10)
    raise ValueError(f"unknown objective {name!r}")


def make_folds(qids: list[str], folds: int, seed: int) -> list[list[str]]:
    order = list(qids)
    random.Random(seed).shuffle(order)
    folds = max(1, min(folds, len(order)))
    return [order[f::folds] for f in range(folds)]


def cross_validate(
    qids: list[str],
    base_run: dict[str, list[tuple[str, float]]],
    sim: Callable[[str, str], float],
    judgments: Judgments,
    grid: tuple[float, ...] = DEFAULT_GRID,
    folds: int = 5,
    seed: int = 13,
    objective: str = "alpha_ndcg@10",
) -> tuple[dict[str, list[str]], list[dict]]:
    """Shuffle qids with `seed`, split into `folds` folds (fewer if there are
    fewer queries). For each fold, choose the lambda with the best mean
    objective on the other folds (ties -> larger lambda) and apply it to the
    held-out fold. Returns the reranked run for every query and one record per
    fold: {fold, lambda, train_score, test_score, test_qids}."""
    reranked = {(q, lam): mmr_rerank(base_run.get(q, [])[:DEPTH], sim, lam) for q in qids for lam in grid}
    score = {key: _objective(objective, r, judgments, key[0]) for key, r in reranked.items()}

    if len(qids) < 2:
        raise ValueError("cross-validation needs at least 2 queries")
    out: dict[str, list[str]] = {}
    records: list[dict] = []
    fold_list = make_folds(qids, folds, seed)
    for f, test in enumerate(fold_list):
        train = [q for q in qids if q not in set(test)]
        means = {lam: float(np.mean([score[(q, lam)] for q in train])) for lam in grid}
        best_lam = max(grid, key=lambda lam: (means[lam], lam))
        for q in test:
            out[q] = reranked[(q, best_lam)]
        records.append({
            "fold": f,
            "lambda": best_lam,
            "train_score": means[best_lam],
            "test_score": float(np.mean([score[(q, best_lam)] for q in test])),
            "test_qids": list(test),
        })
    return out, records
