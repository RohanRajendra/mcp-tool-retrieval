"""End-to-end checks of the Lane E scripts on tiny hand-made fixtures."""
import csv
import json
import math
import shutil
from pathlib import Path

import pytest

FIX = Path(__file__).parent / "fixtures" / "eval"


@pytest.fixture
def work(tmp_path):
    shutil.copytree(FIX / "runs", tmp_path / "runs")
    return tmp_path


def _run_evaluate(work, *extra):
    from scripts import evaluate

    evaluate.main([
        "--runs-dir", str(work / "runs"),
        "--judgments", str(FIX / "claude.jsonl"),
        "--queries", str(FIX / "queries.jsonl"),
        "--results-dir", str(work / "results"),
        "--embeddings", str(FIX / "embeddings.json"),
        *extra,
    ])
    return work / "results"


def _read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def test_evaluate_end_to_end_fixture(work):
    res = _run_evaluate(work)
    rows = {r["system"]: r for r in _read_csv(res / "summary.csv")}

    q01 = (3 / math.log2(3) + 3 / math.log2(4) + 2 / math.log2(5) + 1 / math.log2(6)) / (
        3 + 3 / math.log2(3) + 2 / math.log2(4) + 1 / math.log2(5)
    )
    q02 = (2 / math.log2(3) + 3 / math.log2(4) + 3 / math.log2(5)) / (3 + 3 / math.log2(3) + 2 / math.log2(4))
    q03 = 0.0
    assert float(rows["bm25"]["ndcg@10"]) == pytest.approx((q01 + q02 + q03) / 3, abs=1e-6)

    # The reranked system is built from hybrid and scored too.
    assert {"bm25", "hybrid", "rerank_hybrid"} <= set(rows)
    assert (work / "runs" / "rerank_hybrid.tsv").exists()
    assert all(int(r["unjudged@10"]) == 0 for r in rows.values())
    # q03 has no relevant tools: excluded from recall, and the count says so.
    assert int(rows["bm25"]["recall_n"]) == 2

    for name in ("summary.md", "per_query.csv", "by_category.md", "single_vs_multi.md",
                 "significance.md", "rerank_cv.csv"):
        assert (res / name).exists(), name


def test_evaluate_per_query_and_category_split(work):
    res = _run_evaluate(work)
    per = _read_csv(res / "per_query.csv")
    assert len([r for r in per if r["system"] == "bm25"]) == 3
    q02 = next(r for r in per if r["system"] == "hybrid" and r["query_id"] == "q02")
    assert float(q02["step_coverage@10"]) == 1.0
    assert q02["recall@10"] != "" and per[0].keys() >= {"category", "steps", "alpha_ndcg@10", "redundancy@10"}
    q03 = next(r for r in per if r["system"] == "bm25" and r["query_id"] == "q03")
    assert q03["recall@10"] == ""
    # "git, github" counts in both categories.
    cat = (res / "by_category.md").read_text()
    assert "git" in cat and "github" in cat


def test_evaluate_systems_flag_restricts(work):
    res = _run_evaluate(work, "--systems", "bm25")
    rows = [r["system"] for r in _read_csv(res / "summary.csv")]
    assert rows == ["bm25"]


def test_kappa_sample_is_stratified():
    from scripts.kappa_llm import build_sample

    claude, gemini = {}, {}
    n_per = {0: 30, 1: 30, 2: 30, 3: 10}
    i = 0
    for g, n in n_per.items():
        for _ in range(n):
            claude[("q01", f"t{i:03d}")] = g
            gemini[("q01", f"t{i:03d}")] = g
            i += 1
    # One Claude-graded pair Gemini never saw must never be sampled.
    claude[("q01", "only_claude")] = 3

    sample = build_sample(claude, gemini, per_grade=25, seed=13)
    counts = {g: sum(1 for r in sample if r["claude_grade"] == g) for g in range(4)}
    assert counts == {0: 25, 1: 25, 2: 25, 3: 10}
    assert all(r["tool_id"] != "only_claude" for r in sample)
    assert sample == build_sample(claude, gemini, per_grade=25, seed=13)


def test_kappa_llm_writes_report(tmp_path):
    from scripts import kappa_llm

    kappa_llm.main([
        "--claude", str(FIX / "claude.jsonl"),
        "--gemini", str(FIX / "gemini.jsonl"),
        "--out", str(tmp_path / "kappa_llm.md"),
        "--sample-out", str(tmp_path / "kappa_sample.csv"),
    ])
    md = (tmp_path / "kappa_llm.md").read_text()
    assert "n = 14" in md  # 14 pairs graded by both judges
    assert len(_read_csv(tmp_path / "kappa_sample.csv")) == 14


def test_human_sheet_blind_and_human_kappa(tmp_path):
    from scripts import human_kappa, make_human_sheet

    out = tmp_path / "human_check"
    make_human_sheet.main([
        "--judgments", str(FIX / "claude.jsonl"),
        "--queries", str(FIX / "queries.jsonl"),
        "--tools", str(FIX / "tools.jsonl"),
        "--out-dir", str(out),
        "--per-grade", "2", "1", "2", "2",
    ])
    sheet = _read_csv(out / "sheet.csv")
    key = _read_csv(out / "key.csv")
    assert len(sheet) == 7 and len(key) == 7
    assert list(sheet[0].keys()) == ["pair_id", "query", "narrative", "server", "tool_name",
                                     "description", "parameters", "your_grade", "note"]
    assert all(r["your_grade"] == "" for r in sheet)

    # Fill the sheet with Claude's own grades, leaving one blank.
    claude = {(r["query_id"], r["tool_id"]): r["grade"]
              for r in map(json.loads, open(FIX / "claude.jsonl"))}
    k = {r["pair_id"]: (r["query_id"], r["tool_id"]) for r in key}
    for r in sheet:
        r["your_grade"] = str(claude[k[r["pair_id"]]])
    sheet[0]["your_grade"] = ""
    with open(out / "sheet.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sheet[0].keys()))
        w.writeheader()
        w.writerows(sheet)

    human_kappa.main([
        "--sheet", str(out / "sheet.csv"),
        "--key", str(out / "key.csv"),
        "--claude", str(FIX / "claude.jsonl"),
        "--gemini", str(FIX / "gemini.jsonl"),
        "--out", str(tmp_path / "kappa_human.md"),
    ])
    md = (tmp_path / "kappa_human.md").read_text()
    assert "Blank: 1" in md
    assert "kappa = 1.000" in md  # human == Claude on the 6 graded pairs


def test_human_sheet_refuses_to_overwrite(tmp_path):
    from scripts import make_human_sheet

    args = [
        "--judgments", str(FIX / "claude.jsonl"),
        "--queries", str(FIX / "queries.jsonl"),
        "--tools", str(FIX / "tools.jsonl"),
        "--out-dir", str(tmp_path),
        "--per-grade", "1", "1", "1", "1",
    ]
    make_human_sheet.main(args)
    with pytest.raises(SystemExit):
        make_human_sheet.main(args)


def test_make_figures_writes_four_pngs(work):
    from scripts import make_figures

    res = _run_evaluate(work)
    make_figures.main(["--per-query", str(res / "per_query.csv"), "--out-dir", str(res / "figures")])
    for name in ("main_metrics.png", "redundancy.png", "by_category.png", "single_vs_multistep.png"):
        assert (res / "figures" / name).stat().st_size > 1000, name


def test_compare_runs_changed_and_side_by_side(work, capsys):
    from scripts import compare_runs

    common = ["--runs-dir", str(work / "runs"), "--judgments", str(FIX / "claude.jsonl"),
              "--a", "bm25", "--b", "hybrid"]
    compare_runs.main(common + ["--changed"])
    out = capsys.readouterr().out
    assert "q01" in out and "q02" in out and "q03" not in out

    compare_runs.main(common + ["--query", "q01"])
    out = capsys.readouterr().out
    assert "s2::d" in out and "read-file" in out
