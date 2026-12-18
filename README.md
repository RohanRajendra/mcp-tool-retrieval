# mcp-tool-retrieval

CS6200 course project. Given a developer's request in plain English, rank tools pooled from many
real MCP servers. Equivalent tools from different vendors all count as relevant.

**To set up and rerun every step, see [RUNBOOK.md](RUNBOOK.md).** Its last section reproduces the
report's numbers from the committed files, with no API key and no Docker.

## Overview

- **Tools:** 388 tools from 14 real MCP servers, collected live and frozen (`data/tools.jsonl`).
- **Requests:** 40 developer requests, 18 of them multi-step. Each has a narrative and a step list
  (`data/queries.jsonl`).
- **Systems:** 8. BM25, dense (`BAAI/bge-large-en-v1.5`) and a hybrid of the two (RRF). Then the hybrid
  plus Gemini query rewriting, plus Gemini tool expansion, and plus both. Last, an MMR reranker over two
  of them.
- **Judgments:** Claude Opus 5.5 graded 1,912 query-tool pairs from 0 to 3. Gemini graded the 1,802 pooled
  pairs as a second judge. One person graded 50 pairs blind.
- **Main result:** rewriting plus expansion (`hybrid_rw_ex`) has nDCG@10 0.664, vs 0.489 for the hybrid
  (p = 0.0001). More in `results/KEY_FINDINGS.md`.

## Repo map

| Folder | What is in it |
|---|---|
| `data/` | Tools, queries, Gemini rewrites and expansions, the judging pool, judging packets, judgments (`judgments/`), the human check (`human_check/`), raw tool lists (`raw/`), raw Gemini answers and the cost ledger (`llm_raw/`). Notes: `SELECTION.md`, `SUMMARY.md`, `FREEZE.md`, `POOL.md`. The `sample_judgments*` files are early samples on the 384-tool set. |
| `runs/` | One ranked list per system (8 TSV files). |
| `results/` | Summary tables, per-query scores, significance tests, judge agreement, error analysis, key findings, and `figures/`. |
| `src/mcptr/` | The library: data loading, BM25, dense retrieval, fusion, agent-style systems, reranker, metrics, statistics, run files, and the one Gemini gateway. |
| `scripts/` | One script per pipeline step (order and commands in [RUNBOOK.md](RUNBOOK.md)), plus `servers.json` (pinned servers). |
| `prompts/` | Prompts for query rewriting, tool expansion, the judging rubric, and each judge's output format. |
| `tests/` | Pytest tests, with small fixtures in `tests/fixtures/eval/`. |
| `docs/` | Queries with narratives (`queries.md`), the equivalence rule, the grade contract, the pitch, the presentation brief, a guide to reading the results (`RESULT_INTUITION.md`), `slides/` and `report/`. |

## Tool data

`data/tools.jsonl` has one tool per line, collected live with `tools/list` from 14 pinned MCP
servers in 8 categories (filesystem, Git, Postgres, GitHub, browser, fetch, containers, docs): 388 tools.
The collection is frozen; see `data/FREEZE.md` for the date and the file's SHA-256.

- `data/SUMMARY.md`: tool counts per server, method, and any failures.
- `data/SELECTION.md`: which servers were picked and why.
- `data/FREEZE.md`: when the collection was frozen, counts, and the hash of `tools.jsonl`.
- `data/raw/`: each server's full tool list, plus the exact package, version and image digest used.
  Names, descriptions and schemas are unchanged. Tool fields the MCP SDK does not recognize are dropped.

### Rebuild the data

You need Docker (Colima works) and Python 3.11 or newer.

```bash
colima start
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/collect_tools.py
```

Each server runs in a throwaway container: no access to your files, no Docker socket, all Linux
capabilities dropped, and no real credentials. Versions are pinned in `scripts/servers.json`.

Options:

- `--only ID ...` re-collects some servers (IDs are in `scripts/servers.json`).
- `--build-only` rebuilds `tools.jsonl` and `SUMMARY.md` from `data/raw/` and `data/fallback/`
  without running anything.

Server error output goes to `logs/collect/` (not committed).

### Run the tests

```bash
.venv/bin/python -m pytest -q
```

### Record fields

| Field | Meaning |
|---|---|
| `server_id` | Registry name, or the repo folder for reference servers not in the registry |
| `server_name` | Name the server reports about itself |
| `category` | filesystem, git, postgres, github, browser, fetch, containers, docs |
| `package`, `package_type`, `version` | Pinned package (npm, PyPI, or container image) |
| `registry_url` | Official MCP Registry entry, or `null` if not listed |
| `tool_name`, `title`, `description` | Copied exactly as returned. No cleanup. |
| `input_schema` | As returned |
| `annotations` | As read by the MCP SDK (hints like `readOnlyHint`) |
| `method` | `live_tools_list`, or `readme_fallback` if the server would not start |
| `source_url` | Where fallback tools were copied from (fallback only) |
| `retrieved_at` | When the tool list was fetched (UTC) |
