"""Agreement between the human check and the LLM judges.

Reads the filled sheet and its key, joins with claude.jsonl (and gemini.jsonl
if present), and writes weighted kappa, confusion tables, n, and blank count.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from scripts.kappa_llm import agreement_block, load_grades  # noqa: E402


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sheet", type=Path, default=ROOT / "data/human_check/sheet.csv")
    p.add_argument("--key", type=Path, default=ROOT / "data/human_check/key.csv")
    p.add_argument("--claude", type=Path, default=ROOT / "data/judgments/claude.jsonl")
    p.add_argument("--gemini", type=Path, default=ROOT / "data/judgments/gemini.jsonl")
    p.add_argument("--out", type=Path, default=ROOT / "results/kappa_human.md")
    args = p.parse_args(argv)

    with open(args.key, newline="", encoding="utf-8") as f:
        key = {r["pair_id"]: (r["query_id"], r["tool_id"]) for r in csv.DictReader(f)}
    human, blank, bad = {}, 0, []
    with open(args.sheet, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            g = (r.get("your_grade") or "").strip()
            if not g:
                blank += 1
            elif g in {"0", "1", "2", "3"}:
                human[key[r["pair_id"]]] = int(g)
            else:
                bad.append(r["pair_id"])
    if bad:
        sys.exit(f"Grades must be 0-3. Fix these pairs: {bad}")

    text = ["# Human check vs LLM judges\n",
            f"Pairs on the sheet: {len(key)}. Graded: {len(human)}. Blank: {blank}.\n"]
    judges = [("Claude", args.claude)] + ([("Gemini", args.gemini)] if args.gemini.exists() else [])
    for name, path in judges:
        llm = load_grades(path)
        both = sorted(k for k in human if k in llm)
        text.append(agreement_block(f"Human vs {name}", [human[k] for k in both], [llm[k] for k in both],
                                    "Human", name))
    if len(judges) == 1:
        text.append("Gemini judgments not found; human vs Gemini is pending.\n")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(text))
    print(args.out.read_text())


if __name__ == "__main__":
    main()
