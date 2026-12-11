"""Reading and writing run files: TSV with header query_id, tool_id, rank, score."""
from __future__ import annotations

import csv
from pathlib import Path

HEADER = ["query_id", "tool_id", "rank", "score"]


def write_run(path: Path, results: dict[str, list[tuple[str, float]]], depth: int = 50) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(HEADER)
        for qid in sorted(results):
            for rank, (tid, score) in enumerate(results[qid][:depth], start=1):
                w.writerow([qid, tid, rank, f"{score:.6f}"])


def read_run(path: Path) -> dict[str, list[tuple[str, float]]]:
    rows: dict[str, list[tuple[int, str, float]]] = {}
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f, delimiter="\t")
        for row in r:
            rows.setdefault(row["query_id"], []).append((int(row["rank"]), row["tool_id"], float(row["score"])))
    return {q: [(t, s) for _, t, s in sorted(v)] for q, v in rows.items()}
