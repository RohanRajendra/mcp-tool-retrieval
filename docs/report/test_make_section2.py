"""Tests for docs/report/make_section2.py. Run with the repo's pytest: .venv/bin/python -m pytest docs/report -q"""
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

_spec = importlib.util.spec_from_file_location("make_section2", HERE / "make_section2.py")
ms2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ms2)


def _section(tex: str, qid: str) -> str:
    start = tex.index(r"\qhead{" + qid + "}")
    nxt = tex.find(r"\qhead{", start + 1)
    return tex[start: nxt if nxt != -1 else len(tex)]


def test_escaping():
    assert ms2.esc("git_log") == r"git\_log"
    assert ms2.esc("50% & #1 {x} $y ~ ^") == r"50\% \& \#1 \{x\} \$y \textasciitilde{} \textasciicircum{}"
    assert ms2.esc("I\u2019m \u201ctagged\u201d") == "I'm ``tagged''"


def test_grade3_tools_match_judgments():
    tex = ms2.build(ROOT)
    judgments = [json.loads(line) for line in (ROOT / "data/judgments/claude.jsonl").open()]
    for qid in ms2.SAMPLE:
        expected = sorted(j["tool_id"].split("::", 1)[1] for j in judgments if j["query_id"] == qid and j["grade"] == 3)
        block = _section(tex, qid)
        line = next(l for l in block.splitlines() if r"\textbf{Grade 3:}" in l)
        found = sorted(n.replace(r"\_", "_") for n in re.findall(r"\\texttt\{([^}]*)\}", line))
        assert found == expected, qid


def test_only_the_sample_appears_once_each():
    tex = ms2.build(ROOT)
    queries = [json.loads(line) for line in (ROOT / "data/queries.jsonl").open()]
    assert len(queries) == 40 and len(ms2.SAMPLE) == 8
    for q in queries:
        assert tex.count(r"\qhead{" + q["query_id"] + "}") == (1 if q["query_id"] in ms2.SAMPLE else 0)
