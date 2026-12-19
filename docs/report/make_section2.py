"""Write Section 2 of the report (sample queries, narratives and judgments) from the data.

Reads, never writes: data/queries.jsonl, data/judgments/claude.jsonl, data/tools.jsonl, runs/hybrid.tsv.
Writes: docs/report/section2_queries.tex.

Run from anywhere: .venv/bin/python docs/report/make_section2.py
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "section2_queries.tex"

COMMIT = "481a1d8f1c4bcf0cfefa2f6bc75824e58712af86"
REPO = "https://github.com/RohanRajendra/mcp-tool-retrieval"

# Short server labels, in the style of the grade contract.
LABELS = {
    "modelcontextprotocol/servers/filesystem": "FS-ref",
    "io.github.j0hanz/filesystem-mcp": "FS-j0hanz",
    "modelcontextprotocol/servers/git": "Git-ref",
    "io.github.cyanheads/git-mcp-server": "Git-cyanheads",
    "io.github.github/github-mcp-server": "GitHub",
    "io.github.YawLabs/postgres-mcp": "PG-YawLabs",
    "io.github.antonorlov/mcp-postgres-server": "PG-antonorlov",
    "io.github.microsoft/playwright-mcp": "Playwright",
    "io.github.ChromeDevTools/chrome-devtools-mcp": "ChromeDevTools",
    "modelcontextprotocol/servers/fetch": "Fetch-ref",
    "io.github.YawLabs/fetch-mcp": "Fetch-YawLabs",
    "io.github.L337-org/docker-mcp-server": "Docker-L337",
    "io.github.ofershap/docker": "Docker-ofershap",
    "io.github.upstash/context7": "Context7",
}

# Unicode that pdfLaTeX needs spelled out. Anything else non-ASCII is an error, so nothing is lost silently.
UNICODE = {
    "\u2018": "`", "\u2019": "'", "\u201c": "``", "\u201d": "''",
    "\u2265": r"$\geq$", "\u2264": r"$\leq$", "\u2192": r"$\to$", "\u03b1": r"$\alpha$",
    "\u2014": "---", "\u2013": "--", "\u2026": r"\ldots{}", "\u00d7": r"$\times$",
}
SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "#": r"\#", "$": r"\$", "_": r"\_",
    "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    "<": r"\textless{}", ">": r"\textgreater{}", "|": r"\textbar{}",
}

N_NONREL = 3  # grade-0 examples per query

# The sample shown in the report: covers most kinds of work, single- and multi-step.
# All 40 requests, with every judgment, are in data/queries.jsonl and data/judgments/claude.jsonl.
SAMPLE = ["q06", "q07", "q08", "q12", "q16", "q33", "q38", "q40"]


def esc(text: str) -> str:
    """Escape LaTeX special characters and map Unicode to LaTeX."""
    out = []
    for ch in text:
        if ch in SPECIAL:
            out.append(SPECIAL[ch])
        elif ch in UNICODE:
            out.append(UNICODE[ch])
        elif ord(ch) > 127:
            raise ValueError(f"no LaTeX mapping for {ch!r} (U+{ord(ch):04X}) in {text!r}")
        else:
            out.append(ch)
    return "".join(out)


def tt(name: str) -> str:
    return r"\texttt{" + esc(name) + "}"


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_data(root: Path = ROOT):
    queries = load_jsonl(root / "data/queries.jsonl")
    judgments = load_jsonl(root / "data/judgments/claude.jsonl")
    tools = {f"{t['server_id']}::{t['tool_name']}": t for t in load_jsonl(root / "data/tools.jsonl")}
    hybrid_rank: dict[str, dict[str, int]] = defaultdict(dict)
    with (root / "runs/hybrid.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            hybrid_rank[row["query_id"]][row["tool_id"]] = int(row["rank"])
    return queries, judgments, tools, hybrid_rank


def split_id(tool_id: str) -> tuple[str, str]:
    server, name = tool_id.split("::", 1)
    return server, name


def tool_list(rows: list[dict]) -> str:
    """Tools grouped by server, servers in order of first appearance: `a`, `b` (Label); `c` (Label2).
    Judge-added tools get a dagger."""
    by_server: dict[str, list[str]] = {}
    for r in sorted(rows, key=lambda r: (list(LABELS).index(split_id(r["tool_id"])[0]), split_id(r["tool_id"])[1])):
        server, name = split_id(r["tool_id"])
        mark = r"$^\dagger$" if r.get("source") == "judge_added" else ""
        by_server.setdefault(server, []).append(tt(name) + mark)
    return "; ".join(", ".join(names) + f" ({LABELS[s]})" for s, names in by_server.items())


def nonrelevant_examples(qid: str, rows: list[dict], hybrid_rank: dict[str, dict[str, int]], n: int = N_NONREL):
    """The n grade-0 tools that hybrid ranked highest (only tools hybrid ranked at all)."""
    ranks = hybrid_rank.get(qid, {})
    zero = [r for r in rows if r["grade"] == 0 and r["tool_id"] in ranks]
    zero.sort(key=lambda r: ranks[r["tool_id"]])
    return [(r, ranks[r["tool_id"]]) for r in zero[:n]]


def query_block(q: dict, rows: list[dict], hybrid_rank) -> str:
    qid = q["query_id"]
    lines = [
        # One request = one block that never breaks across pages.
        r"\begin{minipage}{\linewidth}\raggedright",
        r"\qhead{" + esc(qid) + "}{" + esc(q["query"]) + "}",
        r"\noindent\textbf{Narrative.} " + esc(q["narrative"]),
        "",
        r"\noindent\textbf{Steps.} "
        + "; ".join(f"({i}) {esc(s)}" for i, s in enumerate(q["step_list"], 1)) + ".",
        "",
        r"\begin{itemize}",
    ]
    for g in (3, 2, 1):
        sel = [r for r in rows if r["grade"] == g]
        lines.append(rf"\item \textbf{{Grade {g}:}} " + (tool_list(sel) if sel else "none") + ".")
    ex = nonrelevant_examples(qid, rows, hybrid_rank)
    if ex:
        parts = []
        for r, rank in ex:
            server, name = split_id(r["tool_id"])
            parts.append(f"{tt(name)} ({LABELS[server]}), hybrid rank {rank}: {esc(r['reason'])}")
        lines.append(r"\item \textbf{Not relevant (grade 0), examples:}")
        lines.append(r"\begin{itemize}[topsep=0pt]")
        lines.extend(r"\item " + p for p in parts)
        lines.append(r"\end{itemize}")
    lines.append(r"\end{itemize}")
    lines.append(r"\end{minipage}\par\bigskip")
    return "\n".join(lines) + "\n"


def build(root: Path = ROOT) -> str:
    queries, judgments, tools, hybrid_rank = load_data(root)
    by_q: dict[str, list[dict]] = defaultdict(list)
    for j in judgments:
        if j["tool_id"] not in tools:
            raise ValueError(f"unknown tool {j['tool_id']}")
        by_q[j["query_id"]].append(j)
    link = f"{REPO}/blob/{COMMIT}/data/judgments/claude.jsonl"
    qlink = f"{REPO}/blob/{COMMIT}/data/queries.jsonl"
    head = [
        "% Generated by docs/report/make_section2.py from data/queries.jsonl, data/judgments/claude.jsonl,",
        "% data/tools.jsonl and runs/hybrid.tsv. Do not edit by hand.",
        r"\noindent Eight sample requests out of the 40, chosen to cover files, Git, GitHub, databases, "
        r"containers, web pages and browsers, with both single- and multi-step requests. All 40 are in "
        r"\href{" + qlink + r"}{\nolinkurl{data/queries.jsonl}}. "
        r"For each: the request, its narrative, its steps, and every tool "
        r"graded 3, 2 or 1, written as tool names grouped by server (labels below). "
        r"For non-relevant tools, the list shows the three grade-0 tools that \texttt{hybrid} ranked highest, "
        r"with their rank and the judge's reason: real wrong answers a system returned. "
        r"A $^\dagger$ marks a tool the judge added: no system had it in its pool. "
        r"Tool names and reasons are copied from the data.",
        "",
        r"\noindent\textbf{Server labels.} FS-ref, Git-ref, Fetch-ref: the reference servers from "
        r"\texttt{modelcontextprotocol/servers}. FS-j0hanz: j0hanz filesystem. Git-cyanheads: cyanheads Git. "
        r"GitHub: GitHub's official server. PG-YawLabs, PG-antonorlov: Postgres. Playwright and ChromeDevTools: browsers. "
        r"Fetch-YawLabs: YawLabs fetch. Docker-L337, Docker-ofershap: Docker. Context7: library docs.",
        r"\par\bigskip",
        "",
    ]
    by_id = {q["query_id"]: q for q in queries}
    body = [query_block(by_id[qid], by_q[qid], hybrid_rank) for qid in SAMPLE]
    tail = [
        r"\medskip\noindent Every judged pair (1,912), with grades, groups, steps and reasons, is in "
        r"\href{" + link + r"}{\nolinkurl{data/judgments/claude.jsonl}} in the repository (Appendix~\ref{app:links}).",
        "",
    ]
    return "\n".join(head) + "\n" + "\n".join(body) + "\n".join(tail)


def main() -> None:
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
