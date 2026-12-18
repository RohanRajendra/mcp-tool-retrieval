"""Significance test, agreement (weighted kappa), and stratified sampling."""
from __future__ import annotations

import random
from typing import Callable, Hashable, Iterable, TypeVar

import numpy as np

T = TypeVar("T")


def paired_randomization_test(a: list[float], b: list[float], n: int = 10000, seed: int = 13) -> float:
    """Two-sided paired randomization test on the mean difference.

    Each of n trials flips the sign of every per-query difference at random.
    p = (count of trials with |mean| >= observed |mean| + 1) / (n + 1)."""
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if d.shape != (len(a),) or len(a) != len(b):
        raise ValueError("a and b must be equal-length lists")
    if len(d) == 0:
        return 1.0
    observed = abs(d.mean())
    rng = np.random.default_rng(seed)
    signs = rng.choice(np.array([-1.0, 1.0]), size=(n, len(d)))
    perm = np.abs((signs * d).mean(axis=1))
    count = int(np.sum(perm >= observed - 1e-12))
    return (count + 1) / (n + 1)


def confusion(x: list[int], y: list[int], labels=(0, 1, 2, 3)) -> list[list[int]]:
    """Rows are x's labels, columns are y's."""
    if len(x) != len(y):
        raise ValueError("x and y must be the same length")
    idx = {lab: i for i, lab in enumerate(labels)}
    m = [[0] * len(labels) for _ in labels]
    for xi, yi in zip(x, y):
        m[idx[xi]][idx[yi]] += 1
    return m


def weighted_kappa(x: list[int], y: list[int], labels=(0, 1, 2, 3)) -> float:
    """Cohen's kappa with linear weights: disagreement weight |i - j| / (L - 1).
    nan if expected disagreement is 0 (both judges use one label only)."""
    m = np.array(confusion(x, y, labels), dtype=float)
    total = m.sum()
    if total == 0:
        return float("nan")
    L = len(labels)
    i, j = np.indices((L, L))
    w = np.abs(i - j) / (L - 1)
    expected = np.outer(m.sum(axis=1), m.sum(axis=0)) / total
    denom = (w * expected).sum()
    if denom == 0:
        return float("nan")
    return float(1 - (w * m).sum() / denom)


def stratified_sample(
    items: Iterable[T],
    key: Callable[[T], Hashable],
    counts: dict[Hashable, int],
    seed: int,
) -> list[T]:
    """For each stratum in `counts` (in its key order), draw that many items at
    random without replacement, or all of them if there are fewer. Input order
    is kept as given, so pass items in a fixed order for reproducibility."""
    items = list(items)
    rng = random.Random(seed)
    out: list[T] = []
    for stratum, n in counts.items():
        pool = [it for it in items if key(it) == stratum]
        out.extend(pool if len(pool) <= n else rng.sample(pool, n))
    return out
