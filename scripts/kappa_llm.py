"""Agreement between the Claude and Gemini judges (weighted Cohen's kappa).

Joins the two judgment files on (query_id, tool_id). Reports kappa on the
contract sample (25 pairs per Claude grade, seed 13, drawn from pairs both
judges graded) and on all overlapping pairs. Reads local files only.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcptr.stats import confusion, stratified_sample, weighted_kappa  # noqa: E402

LABELS = (0, 1, 2, 3)


def load_grades(path: Path) -> dict[tuple[str, str], int]:
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                out[(r["query_id"], r["tool_id"])] = int(r["grade"])
    return out


def build_sample(claude: dict, gemini: dict, per_grade: int = 25, seed: int = 13) -> list[dict]:
    both = sorted(set(claude) & set(gemini))
    rows = [{"query_id": q, "tool_id": t, "claude_grade": claude[(q, t)], "gemini_grade": gemini[(q, t)]}
            for q, t in both]
    return stratified_sample(rows, key=lambda r: r["claude_grade"], counts={g: per_grade for g in LABELS}, seed=seed)


def agreement_block(title: str, x: list[int], y: list[int], xname: str, yname: str) -> str:
    n = len(x)
    k = weighted_kappa(x, y, LABELS) if n else float("nan")
    exact = sum(a == b for a, b in zip(x, y)) / n if n else float("nan")
    within1 = sum(abs(a - b) <= 1 for a, b in zip(x, y)) / n if n else float("nan")
    m = confusion(x, y, LABELS)
    lines = [f"## {title}\n",
             f"- n = {n}",
             f"- weighted kappa = {k:.3f} (linear weights)",
             f"- exact match = {exact:.1%}",
             f"- within ±1 = {within1:.1%}\n",
             f"Rows: {xname} grade. Columns: {yname} grade.\n",
             f"| {xname} \\ {yname} | " + " | ".join(map(str, LABELS)) + " | total |",
             "|---|" + "---|" * (len(LABELS) + 1)]
    for lab, row in zip(LABELS, m):
        lines.append(f"| **{lab}** | " + " | ".join(map(str, row)) + f" | {sum(row)} |")
    lines.append("| total | " + " | ".join(str(sum(r[i] for r in m)) for i in range(len(LABELS))) + f" | {n} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--claude", type=Path, default=ROOT / "data/judgments/claude.jsonl")
    p.add_argument("--gemini", type=Path, default=ROOT / "data/judgments/gemini.jsonl")
    p.add_argument("--out", type=Path, default=ROOT / "results/kappa_llm.md")
    p.add_argument("--sample-out", type=Path, default=ROOT / "data/judgments/kappa_sample.csv")
    p.add_argument("--per-grade", type=int, default=25)
    p.add_argument("--seed", type=int, default=13)
    args = p.parse_args(argv)

    claude, gemini = load_grades(args.claude), load_grades(args.gemini)
    both = sorted(set(claude) & set(gemini))
    sample = build_sample(claude, gemini, args.per_grade, args.seed)

    args.sample_out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.sample_out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["query_id", "tool_id", "claude_grade", "gemini_grade"])
        w.writeheader()
        w.writerows(sample)

    per_grade = {g: sum(r["claude_grade"] == g for r in sample) for g in LABELS}
    text = [
        "# Agreement between the two LLM judges (Claude vs Gemini)\n",
        f"Claude graded {len(claude)} pairs; Gemini graded {len(gemini)}; both graded {len(both)}. "
        f"Pairs only one judge graded: Claude-only {len(set(claude) - set(gemini))}, "
        f"Gemini-only {len(set(gemini) - set(claude))}.\n",
        f"Contract sample: up to {args.per_grade} pairs per Claude grade, seed {args.seed}, from pairs both "
        f"judges graded. Drawn per grade: " + ", ".join(f"{g}: {n}" for g, n in per_grade.items()) + ".\n",
        agreement_block("Contract sample", [r["claude_grade"] for r in sample],
                        [r["gemini_grade"] for r in sample], "Claude", "Gemini"),
        agreement_block("All overlapping pairs", [claude[k] for k in both], [gemini[k] for k in both],
                        "Claude", "Gemini"),
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(text))
    print(args.out.read_text())


if __name__ == "__main__":
    main()
