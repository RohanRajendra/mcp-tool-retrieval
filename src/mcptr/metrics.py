"""Ranking metrics at a cutoff k.

`ranked` is a list of tool IDs, best first. A tool with no judgment counts as
grade 0; `unjudged_at_k` counts those separately so missing judgments are visible.
"""
from __future__ import annotations

import math


def _discount(rank: int) -> float:
    """rank starts at 1."""
    return 1.0 / math.log2(rank + 1)


def ndcg_at_k(ranked: list[str], grades: dict[str, int], k: int = 10) -> float:
    """nDCG with linear gain (gain = grade). Ideal = all judged grades sorted
    descending. 0.0 if the ideal is 0."""
    dcg = sum(grades.get(t, 0) * _discount(i) for i, t in enumerate(ranked[:k], 1))
    ideal = sorted(grades.values(), reverse=True)[:k]
    idcg = sum(g * _discount(i) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg > 0 else 0.0


def recall_at_k(ranked: list[str], grades: dict[str, int], k: int = 10, min_grade: int = 2) -> float | None:
    """Share of relevant tools (grade >= min_grade) in the top k. None if the
    query has no relevant tools; callers exclude it from the mean."""
    relevant = {t for t, g in grades.items() if g >= min_grade}
    if not relevant:
        return None
    return len(relevant.intersection(ranked[:k])) / len(relevant)


def _alpha_gain(tool_groups: list[str], seen: dict[str, int], alpha: float) -> float:
    return sum((1 - alpha) ** seen.get(g, 0) for g in tool_groups)


def alpha_ndcg_at_k(
    ranked: list[str],
    grades: dict[str, int],
    groups: dict[str, list[str]],
    k: int = 10,
    alpha: float = 0.5,
) -> float:
    """alpha-nDCG. Only tools with grade >= 2 contribute. A tool's gain is the
    sum over its groups of (1 - alpha) ** (times that group appeared above it).
    Same log2 discount as nDCG.

    The ideal ranking is built greedily (at each rank, pick the judged tool with
    the largest gain given the groups already shown). Computing the exact ideal
    is NP-hard; the greedy ideal is the standard approximation (Clarke et al.,
    2008), so values can in rare cases slightly exceed 1."""

    def contributing(t: str) -> list[str]:
        return groups.get(t, []) if grades.get(t, 0) >= 2 else []

    seen: dict[str, int] = {}
    dcg = 0.0
    for i, t in enumerate(ranked[:k], 1):
        gs = contributing(t)
        dcg += _alpha_gain(gs, seen, alpha) * _discount(i)
        for g in gs:
            seen[g] = seen.get(g, 0) + 1

    pool = sorted(t for t in grades if contributing(t))
    seen = {}
    idcg = 0.0
    for i in range(1, k + 1):
        if not pool:
            break
        best = max(pool, key=lambda t: _alpha_gain(contributing(t), seen, alpha))  # first max wins: ties by id
        gain = _alpha_gain(contributing(best), seen, alpha)
        if gain <= 0:
            break
        idcg += gain * _discount(i)
        for g in contributing(best):
            seen[g] = seen.get(g, 0) + 1
        pool.remove(best)
    return dcg / idcg if idcg > 0 else 0.0


def redundancy_at_k(ranked: list[str], grades: dict[str, int], groups: dict[str, list[str]], k: int = 10) -> int:
    """Number of top-k tools with grade >= 2 that share at least one group with
    a (grade >= 2) tool ranked above them."""
    seen: set[str] = set()
    count = 0
    for t in ranked[:k]:
        if grades.get(t, 0) < 2:
            continue
        gs = set(groups.get(t, []))
        if gs & seen:
            count += 1
        seen |= gs
    return count


def step_coverage_at_k(ranked: list[str], tool_steps: dict[str, list[int]], n_steps: int, k: int = 10) -> float:
    """Share of the query's steps (1..n_steps) done fully by at least one top-k tool."""
    if n_steps <= 0:
        raise ValueError("n_steps must be >= 1")
    covered = {s for t in ranked[:k] for s in tool_steps.get(t, []) if 1 <= s <= n_steps}
    return len(covered) / n_steps


def unjudged_at_k(ranked: list[str], grades: dict[str, int], k: int = 10) -> int:
    return sum(1 for t in ranked[:k] if t not in grades)
