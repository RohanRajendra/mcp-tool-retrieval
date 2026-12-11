"""Tests for the duplicate-aware MMR reranker and its cross-validation."""
import numpy as np
import pytest

from mcptr.metrics import alpha_ndcg_at_k
from mcptr.qrels import groups as q_groups, grades as q_grades
from mcptr.rerank import cross_validate, embedding_sim, mmr_rerank


def _sim_table(pairs):
    table = {}
    for (x, y), s in pairs.items():
        table[(x, y)] = s
        table[(y, x)] = s

    def sim(x, y):
        return table.get((x, y), 0.0)

    return sim


def test_mmr_lambda_one_keeps_order():
    cands = [("a", 0.9), ("b", 0.8), ("c", 0.2), ("d", 0.1)]
    sim = _sim_table({("a", "b"): 1.0, ("c", "d"): 1.0})
    assert mmr_rerank(cands, sim, lam=1.0) == ["a", "b", "c", "d"]


def test_mmr_demotes_near_duplicate():
    cands = [("a", 3.0), ("b", 2.0), ("c", 1.0)]
    sim = _sim_table({("a", "b"): 1.0})
    # Normalized rel: a=1, b=0.5, c=0. After a: b -> 0.25-0.5=-0.25, c -> 0.
    assert mmr_rerank(cands, sim, lam=0.5) == ["a", "c", "b"]


def test_mmr_returns_every_candidate_once():
    cands = [(f"t{i}", 30 - i) for i in range(30)]
    out = mmr_rerank(cands, lambda x, y: 0.5, lam=0.3)
    assert sorted(out) == sorted(t for t, _ in cands)


def test_mmr_ties_break_by_original_rank():
    # Equal scores, no similarity: keep the input order.
    cands = [("z", 1.0), ("y", 1.0), ("x", 1.0)]
    assert mmr_rerank(cands, lambda a, b: 0.0, lam=0.7) == ["z", "y", "x"]


def test_embedding_sim_is_cosine():
    m = np.array([[1.0, 0.0], [3.0, 0.0], [0.0, 2.0]], dtype=np.float32)
    sim = embedding_sim(["a", "b", "c"], m)
    assert sim("a", "b") == pytest.approx(1.0)
    assert sim("a", "c") == pytest.approx(0.0)


# ---------- cross-validation ----------

def _cv_fixture():
    """10 queries. Odd ones are 'duplicate' queries where diversifying helps;
    even ones are 'distinct' queries where it hurts. So the best lambda on any
    subset depends on which queries are in it."""
    sim = _sim_table({("a", "b"): 1.0})
    run, judg = {}, {}
    for i in range(10):
        qid = f"q{i:02d}"
        run[qid] = [("a", 3.0), ("b", 2.0), ("c", 1.0)]
        if i % 2:  # a, b same job; c a second job
            judg[qid] = {
                "a": {"grade": 3, "groups": ["g1"], "steps": [1]},
                "b": {"grade": 3, "groups": ["g1"], "steps": [1]},
                "c": {"grade": 3, "groups": ["g2"], "steps": [1]},
            }
        else:  # a, b distinct jobs; c useless
            judg[qid] = {
                "a": {"grade": 3, "groups": ["g1"], "steps": [1]},
                "b": {"grade": 3, "groups": ["g2"], "steps": [1]},
                "c": {"grade": 0, "groups": [], "steps": []},
            }
    # Unbalance the split so folds disagree: drop three 'distinct' queries.
    for q in ("q00", "q02", "q04"):
        run.pop(q)
        judg.pop(q)
    return list(run), run, sim, judg


def _score(qid, run, sim, judg, lam):
    ranked = mmr_rerank(run[qid][:30], sim, lam)
    return alpha_ndcg_at_k(ranked, q_grades(judg, qid), q_groups(judg, qid))


def test_cv_never_tunes_on_test_fold():
    qids, run, sim, judg = _cv_fixture()
    grid = tuple(i / 10 for i in range(11))
    reranked, records = cross_validate(qids, run, sim, judg, grid=grid, folds=5, seed=13)

    # Folds partition the queries.
    seen = [q for r in records for q in r["test_qids"]]
    assert sorted(seen) == sorted(qids)
    assert len(records) == 5

    for r in records:
        train = [q for q in qids if q not in r["test_qids"]]
        means = {lam: np.mean([_score(q, run, sim, judg, lam) for q in train]) for lam in grid}
        best = max(means.values())
        want_lam = max(lam for lam, m in means.items() if m == best)  # ties -> larger
        assert r["lambda"] == want_lam
        assert r["train_score"] == pytest.approx(best)
        for q in r["test_qids"]:
            assert reranked[q] == mmr_rerank(run[q][:30], sim, want_lam)


def test_cv_test_fold_change_does_not_move_its_lambda():
    """Flipping the judgments of held-out queries must not change the lambda
    used for them."""
    qids, run, sim, judg = _cv_fixture()
    _, records = cross_validate(qids, run, sim, judg, folds=5, seed=13)
    rec = records[0]
    flipped = {q: dict(v) for q, v in judg.items()}
    for q in rec["test_qids"]:
        flipped[q] = {
            "a": {"grade": 0, "groups": [], "steps": []},
            "b": {"grade": 0, "groups": [], "steps": []},
            "c": {"grade": 3, "groups": ["gz"], "steps": [1]},
        }
    _, records2 = cross_validate(qids, run, sim, flipped, folds=5, seed=13)
    assert records2[0]["test_qids"] == rec["test_qids"]
    assert records2[0]["lambda"] == rec["lambda"]
