"""Hand-worked cases for metrics.py and stats.py."""
import math

import pytest

from mcptr.metrics import (
    alpha_ndcg_at_k,
    ndcg_at_k,
    recall_at_k,
    redundancy_at_k,
    step_coverage_at_k,
    unjudged_at_k,
)
from mcptr.stats import (
    confusion,
    paired_randomization_test,
    stratified_sample,
    weighted_kappa,
)


# ---------- nDCG ----------

def test_ndcg_perfect_is_one():
    grades = {"a": 3, "b": 2, "c": 1, "d": 0}
    assert ndcg_at_k(["a", "b", "c", "d"], grades) == pytest.approx(1.0, abs=1e-12)


def test_ndcg_hand_case():
    grades = {"a": 3, "b": 2, "c": 0}
    dcg = 3 / math.log2(3) + 2 / math.log2(4)
    idcg = 3 + 2 / math.log2(3)
    assert ndcg_at_k(["c", "a", "b"], grades) == pytest.approx(dcg / idcg, abs=1e-9)


def test_ndcg_zero_when_nothing_relevant():
    assert ndcg_at_k(["a", "b"], {"a": 0, "b": 0}) == 0.0


def test_ndcg_unjudged_counts_as_zero():
    # "x" is not judged: it takes rank 1 but earns nothing.
    grades = {"a": 3}
    assert ndcg_at_k(["x", "a"], grades) == pytest.approx(1 / math.log2(3), abs=1e-12)


def test_ndcg_cuts_at_k():
    grades = {"a": 3, "b": 3}
    # b is at rank 3, outside k=2; ideal has both in the top 2.
    assert ndcg_at_k(["a", "x", "b"], grades, k=2) == pytest.approx(
        3 / (3 + 3 / math.log2(3)), abs=1e-12
    )


# ---------- Recall ----------

def test_recall_none_when_no_relevant():
    assert recall_at_k(["a", "b"], {"a": 1, "b": 0}) is None


def test_recall_counts_grade_two_and_three_only():
    grades = {"a": 3, "b": 2, "c": 1, "d": 3}
    # a and b found, d missed (outside k), c is not relevant.
    assert recall_at_k(["a", "c", "b", "d"], grades, k=3) == pytest.approx(2 / 3)


# ---------- alpha-nDCG ----------

def test_alpha_ndcg_penalizes_repeat():
    grades = {"a": 3, "b": 3, "c": 3}
    groups = {"a": ["g1"], "b": ["g1"], "c": ["g2"]}
    repeat = alpha_ndcg_at_k(["a", "b", "c"], grades, groups)
    diverse = alpha_ndcg_at_k(["a", "c", "b"], grades, groups)
    assert repeat < diverse
    assert diverse == pytest.approx(1.0, abs=1e-12)


def test_alpha_ndcg_hand_case():
    grades = {"a": 3, "b": 2, "c": 3}
    groups = {"a": ["g1"], "b": ["g1"], "c": ["g2"]}
    # ranked [a, b, c]: gains 1, 0.5, 1
    dcg = 1 + 0.5 / math.log2(3) + 1 / math.log2(4)
    # greedy ideal: a (1), c (1), b (0.5)
    idcg = 1 + 1 / math.log2(3) + 0.5 / math.log2(4)
    assert alpha_ndcg_at_k(["a", "b", "c"], grades, groups) == pytest.approx(dcg / idcg, abs=1e-12)


def test_alpha_ndcg_ignores_low_grades():
    # c is grade 1; even with a group label it earns nothing.
    grades = {"a": 3, "c": 1}
    groups = {"a": ["g1"], "c": ["g2"]}
    assert alpha_ndcg_at_k(["c", "a"], grades, groups) == pytest.approx(1 / math.log2(3), abs=1e-12)


def test_alpha_ndcg_multi_group_tool():
    # a counts toward g1 and g2 (gain 2); b then repeats g1 (gain 0.5).
    grades = {"a": 3, "b": 3}
    groups = {"a": ["g1", "g2"], "b": ["g1"]}
    dcg = 2 + 0.5 / math.log2(3)
    assert alpha_ndcg_at_k(["a", "b"], grades, groups) == pytest.approx(1.0, abs=1e-12)
    dcg_rev = 1 + 1.5 / math.log2(3)  # b first (g1), then a (g1 half + g2 full)
    assert alpha_ndcg_at_k(["b", "a"], grades, groups) == pytest.approx(dcg_rev / dcg, abs=1e-12)


# ---------- Redundancy ----------

def test_redundancy_counts_repeats():
    grades = {"a": 3, "b": 2, "c": 3}
    groups = {"a": ["g1"], "b": ["g1"], "c": ["g2"]}
    assert redundancy_at_k(["a", "b", "c"], grades, groups) == 1


def test_redundancy_ignores_low_grade_tools():
    grades = {"a": 3, "b": 1}
    groups = {"a": ["g1"], "b": ["g1"]}
    assert redundancy_at_k(["a", "b"], grades, groups) == 0


# ---------- Step coverage ----------

def test_step_coverage():
    tool_steps = {"a": [1], "b": [1]}
    assert step_coverage_at_k(["a", "b"], tool_steps, n_steps=2) == 0.5


def test_step_coverage_outside_k_does_not_count():
    tool_steps = {"a": [1], "b": [2]}
    assert step_coverage_at_k(["a", "x", "b"], tool_steps, n_steps=2, k=2) == 0.5


# ---------- Unjudged ----------

def test_unjudged_at_k():
    assert unjudged_at_k(["a", "x", "y", "b"], {"a": 0, "b": 3}, k=3) == 2


# ---------- Randomization test ----------

def test_randomization_identical_runs_p_is_one():
    a = [0.1, 0.5, 0.9, 0.3]
    assert paired_randomization_test(a, list(a)) == 1.0


def test_randomization_clear_difference_is_small():
    a = [1.0] * 20
    b = [0.0] * 20
    p = paired_randomization_test(a, b, n=2000)
    # Only the all-same-sign flips match; p is near 1/2001 * (1 + ~0).
    assert p < 0.01


def test_randomization_is_symmetric_and_seeded():
    a = [0.2, 0.4, 0.9, 0.1, 0.6]
    b = [0.3, 0.1, 0.5, 0.2, 0.2]
    assert paired_randomization_test(a, b) == paired_randomization_test(b, a)
    assert paired_randomization_test(a, b) == paired_randomization_test(a, b)


# ---------- Kappa ----------

def test_kappa_matches_sklearn():
    from sklearn.metrics import cohen_kappa_score

    x = [0, 1, 2, 3, 3, 2, 1, 0, 2, 3, 1, 0, 2, 2]
    y = [0, 2, 2, 3, 2, 2, 0, 0, 3, 3, 1, 1, 1, 2]
    want = cohen_kappa_score(x, y, weights="linear", labels=[0, 1, 2, 3])
    assert weighted_kappa(x, y) == pytest.approx(want, abs=1e-12)


def test_kappa_perfect_agreement_is_one():
    assert weighted_kappa([0, 1, 2, 3], [0, 1, 2, 3]) == pytest.approx(1.0)


def test_confusion_rows_are_x_cols_are_y():
    m = confusion([0, 0, 3], [0, 1, 3])
    assert m[0] == [1, 1, 0, 0]
    assert m[3] == [0, 0, 0, 1]
    assert sum(map(sum, m)) == 3


# ---------- Stratified sampling ----------

def test_stratified_sample_takes_all_when_short_and_is_seeded():
    items = [{"id": i, "g": i % 3} for i in range(30)]  # 10 per grade 0,1,2
    got = stratified_sample(items, key=lambda r: r["g"], counts={0: 4, 1: 20, 2: 10, 3: 5}, seed=13)
    by = {g: [r for r in got if r["g"] == g] for g in range(4)}
    assert [len(by[g]) for g in range(4)] == [4, 10, 10, 0]
    again = stratified_sample(items, key=lambda r: r["g"], counts={0: 4, 1: 20, 2: 10, 3: 5}, seed=13)
    assert got == again
