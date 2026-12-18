# Runbook

How to set up the project and run each step of the pipeline, in order.

Most steps run offline from files already in the repo. A few steps call a paid API (Gemini) or need
live MCP servers (Docker). Their outputs are committed, so you can reproduce every result without them.

Only want the numbers? Go to [Reproduce the report's numbers](#reproduce-the-reports-numbers).

Times below were measured on 2026-12-18 on an Apple M4 Mac (16 GB), unless a step says otherwise.

## Setup

You need Python 3.13 and git.

```bash
git clone https://github.com/RohanRajendra/mcp-tool-retrieval.git
```

```bash
cd mcp-tool-retrieval
```

```bash
python3.13 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

Check the install. No test should fail (about 12 s). One test, `test_dense_encoder_smoke`, is skipped
until the model below is downloaded. The tests need no network and no API key.

```bash
.venv/bin/python -m pytest -q
```

**The embedding model.** Dense retrieval and the reranker use `BAAI/bge-large-en-v1.5`. It downloads
once, on first use (1.34 GB), into your Hugging Face cache. After that it loads from the cache. Our offline
checks also set `HF_HUB_OFFLINE=1`, which keeps the Hugging Face library from going online.

**No GPU needed.** On a Mac the model uses Apple's MPS; anywhere else it runs on the CPU
(`src/mcptr/dense.py`). CPU times were not measured.

**API key (paid steps only).** The Gemini steps (2a, 6) read `GEMINI_API_KEY` from a `.env` file in the
repo root. `.env` is in `.gitignore`. No other step needs it. Put this line in it:

```text
GEMINI_API_KEY=your-key-here
```

## At a glance

| Step | Script | Rerun offline from repo files? | Needs |
|---|---|---|---|
| 1. Collect tools | `collect_tools.py` | Yes, with `--build-only` | Live run: Docker, network |
| 2a. Rewrite queries, expand tools | `rewrite_queries.py`, `expand_tools.py` | Not needed (outputs committed) | Gemini key (paid), network |
| 2b. Retrieval runs | `run_retrieval.py` | Yes | Model download once |
| 3. Pool | `build_pool.py` | Yes | - |
| 4. Judging packets | `make_judging_packets.py` | Yes (see the note on q03, q04) | - |
| 5. Claude judgments | (no script), `merge_judgments.py` | No (input files not in repo) | Claude Code |
| 6. Second judge | `second_judge.py` | Not needed (output committed) | Gemini key (paid), network |
| 7. Evaluation | `evaluate.py` | Yes | Model download once |
| 8. Judge agreement (kappa) | `kappa_llm.py` | Yes | - |
| 9. Human check | `make_human_sheet.py`, `human_kappa.py` | Yes | A person to grade |
| 10. Figures | `make_figures.py`, `make_headline_figure.py` | Yes | - |
| 11. Error analysis | `compare_runs.py` | Yes | Written by hand |

## Steps

Run every command from the repo root.

### 1. Collect tools

Turns each server's saved tool list into one file of 388 tools. This rebuild runs no servers:

```bash
.venv/bin/python scripts/collect_tools.py --build-only
```

- **In:** `data/raw/*.json` (each server's saved tool list), `scripts/servers.json`.
- **Out:** `data/tools.jsonl`, `data/SUMMARY.md`.
- **Time:** under 1 s. **Needs:** nothing.
- **Check:** the hash must equal the one in `data/FREEZE.md`. Only the "Generated ... on" date in
  `data/SUMMARY.md` changes.

```bash
shasum -a 256 data/tools.jsonl
```

**Live collection (not needed to reproduce).** This starts each server in a locked-down Docker
container and asks it for its tool list. Details: `README.md` ("Rebuild the data") and `data/SELECTION.md`.

```bash
.venv/bin/python scripts/collect_tools.py
```

- **Out:** overwrites `data/raw/<id>.json`, `data/tools.jsonl`, `data/SUMMARY.md`; logs in `logs/collect/`.
- **Time:** the per-server times in `data/SUMMARY.md` add up to about 98 s. Image downloads come on top.
- **Needs:** Docker (Colima works) and network. It pulls `node:24-bookworm`,
  `ghcr.io/astral-sh/uv:python3.12-bookworm`, `ghcr.io/github/github-mcp-server:2.1.0` and `postgres:16`.
  The GitHub server runs from its image. Each other server downloads its pinned npm or PyPI package.
- **Warning:** it writes new `retrieved_at` times, so the hash no longer matches `data/FREEZE.md`.
  `--only ID ...` re-collects only some servers (IDs are in `scripts/servers.json`).

### 2a. Rewrite queries and expand tools (Gemini, paid, done)

Two scripts wrote the extra text that the agent-style systems use. Their outputs and Gemini's raw
answers are committed. You don't need to rerun them.

| Script | Out | Raw answers | Our run |
|---|---|---|---|
| `rewrite_queries.py` | `data/rewrites.jsonl` (step queries for all 40 queries) | `data/llm_raw/rewrite_queries/` | 1 request, $0.0062 |
| `expand_tools.py` | `data/expansions.jsonl` (5 example requests for each of the 388 tools) | `data/llm_raw/expand_tools/` | 13 requests (3 were errors), $0.2281, about 2 min |

Costs and times come from the usage ledger, `data/llm_raw/usage.jsonl`.

The commands below are dry runs: they print how many requests would be sent and the worst-case cost,
and send nothing. Remove `--dry-run` to run for real.

```bash
.venv/bin/python scripts/rewrite_queries.py --dry-run
```

```bash
.venv/bin/python scripts/expand_tools.py --dry-run
```

- **In:** `data/queries.jsonl` (query text only) and `prompts/rewrite_queries.md`; `data/tools.jsonl` and
  `prompts/expand_tools.md` (`expand_tools.py` also reads `data/queries.jsonl`, to flag any example that
  equals a query).
- **Out:** the files in the table above. Each request is also added to `data/llm_raw/usage.jsonl`.
- **Needs:** `GEMINI_API_KEY`, network. Model `gemini-3.8-flash`.
- **Safety:** every Gemini call goes through `src/mcptr/gemini.py`. It stops at $3.00 or 150 requests
  in the ledger (change with `GEMINI_MAX_USD`, `GEMINI_MAX_REQUESTS`). A batch whose raw answer is already
  saved in `data/llm_raw/` is never sent again. All raw answers are committed, so by the code a dry run
  should report 0 requests to make. (We did not run these scripts for this runbook.)

### 2b. Retrieval runs

Ranks all 388 tools for each query with six systems.

```bash
.venv/bin/python scripts/run_retrieval.py
```

- **In:** `data/tools.jsonl`, `data/queries.jsonl`, `data/rewrites.jsonl`, `data/expansions.jsonl`.
- **Out:** `runs/<system>.tsv` for `bm25`, `dense`, `hybrid`, `hybrid_rw`, `hybrid_ex`, `hybrid_rw_ex`
  (top 50 per query; columns `query_id`, `tool_id`, `rank`, `score`). An embedding cache in
  `runs/embeddings/` (not committed).
- **Time:** about 3 min (dense 80 s, hybrid_ex 99 s, the rest about 1 s or less). Plus the model download
  on the first run.
- **Needs:** the model (network once). No API key.
- **Check:** `git status --short runs` prints nothing. In our check from a fresh clone, all six files came
  out byte for byte the same.

The two reranked runs (`rerank_hybrid`, `rerank_hybrid_rw_ex`) are built in step 7.

### 3. Pool

Collects the tools to judge: the top 10 of each system, and the top 30 of `hybrid` and `hybrid_rw_ex`.

```bash
.venv/bin/python scripts/build_pool.py
```

- **In:** the six run files from step 2b.
- **Out:** `data/pool.jsonl` (1,802 query-tool pairs), `data/POOL.md` (pool stats).
- **Time:** under 1 s. **Needs:** nothing.

### 4. Judging packets

Writes one packet per query for the judges. Tools are shuffled (seed 13), with no ranks, scores or system names.

```bash
.venv/bin/python scripts/make_judging_packets.py
```

- **In:** `data/queries.jsonl`, `data/pool.jsonl`, `data/tools.jsonl`.
- **Out:** `data/judging/packets/<query_id>.json` and `.md` (40 of each).
- **Time:** under 1 s. **Needs:** nothing.
- **Note:** a rerun today changes the packets for q03 and q04. Their narratives in `data/queries.jsonl` were
  corrected after judging (`docs/queries.md`, "Changes"). The committed packets are what both judges saw.
  To put them back:

```bash
git restore data/judging/packets
```

### 5. Claude judgments

**5a. Judging (no script).** Claude Opus 5.5, run as Claude Code subagents, graded every pooled pair from
0 to 3 and added relevant tools the pool missed. Prompts: `prompts/judge_rubric.md` and
`prompts/judge_output_claude.md`. Output: one file per query in `data/judgments/parts/`. The full method is
in `data/judgments/JUDGING.md`. This step can't be rerun with a command.

**5b. Merge and check.**

```bash
.venv/bin/python scripts/merge_judgments.py
```

- **In:** `data/judgments/parts/*.jsonl`, `data/pool.jsonl`, `data/tools.jsonl`, `data/queries.jsonl`.
- **Out:** `data/judgments/claude.jsonl` (1,912 graded pairs). Written only if every check passes.
- **Time:** under 1 s. `--check q07` checks only the part files of the queries you name and writes nothing.
- **Note:** `data/judgments/parts/` is not in the repo (the `parts/` line in `.gitignore` skips it). From a
  clone this step fails. Use the committed `claude.jsonl`.

### 6. Second judge (Gemini, paid, done)

Gemini grades every pooled pair with the same rubric. These grades are used only to measure agreement
(steps 8 and 9c). All scores use Claude's grades.

```bash
.venv/bin/python scripts/second_judge.py --dry-run
```

- **In:** `data/judging/packets/*.json`, `prompts/judge_rubric.md`, `prompts/judge_output_gemini.md`.
- **Out:** `data/judgments/gemini.jsonl` (1,802 graded pairs); raw answers in `data/llm_raw/second_judge/`.
  Each request is also added to `data/llm_raw/usage.jsonl`.
- **Our run:** 40 requests, $0.7670, about 3 min (from `data/llm_raw/usage.jsonl`).
- **Needs:** `GEMINI_API_KEY`, network. Remove `--dry-run` to run for real (see the safety note in step 2a).

### 7. Evaluation

Builds the two reranked runs, scores every system on Claude's grades, and runs significance tests.

```bash
.venv/bin/python scripts/evaluate.py
```

- **In:** the six run files in `runs/`, `data/judgments/claude.jsonl`, `data/queries.jsonl`,
  `data/tools.jsonl` (the reranker embeds each tool's text).
- **Out:** `runs/rerank_hybrid.tsv`, `runs/rerank_hybrid_rw_ex.tsv`, and in `results/`: `per_query.csv`,
  `summary.csv`, `summary.md`, `by_category.md`, `single_vs_multi.md`, `significance.md`, `rerank_cv.csv`.
  It also fills the embedding cache in `runs/embeddings/` if step 2b has not.
- **Time:** about 80 s from a fresh clone (model already downloaded). About 10 s if step 2b already filled
  the embedding cache.
- **Needs:** the model (network once). No API key.
- **Options:** `--results-dir DIR` writes the tables elsewhere. The reranked runs still go to `--runs-dir`
  (default `runs/`).

### 8. Judge agreement (kappa)

Weighted kappa between Claude and Gemini.

```bash
.venv/bin/python scripts/kappa_llm.py
```

- **In:** `data/judgments/claude.jsonl`, `data/judgments/gemini.jsonl`.
- **Out:** `results/kappa_llm.md`, `data/judgments/kappa_sample.csv` (100 pairs: 25 per Claude grade, seed 13).
- **Time:** under 1 s. **Needs:** nothing.

### 9. Human check

**9a. Make the blind sheet (done).** 50 pairs, 12/13/12/13 per Claude grade 0–3 (seed 7), with no LLM grades.

```bash
.venv/bin/python scripts/make_human_sheet.py
```

- **In:** `data/judgments/claude.jsonl`, `data/queries.jsonl`, `data/tools.jsonl`.
- **Out:** `data/human_check/sheet.csv` and `data/human_check/key.csv`.
- It refuses to overwrite an existing sheet. `--force` overwrites it and loses the grades in it.
- To rebuild the sheet without touching the graded one, write it to another folder. Our rebuild gave the
  same `key.csv`, and the same `sheet.csv` apart from the empty grade columns.

```bash
.venv/bin/python scripts/make_human_sheet.py --out-dir /tmp/human_check
```

**9b. Grade by hand.** A person fills the `your_grade` column (0–3) in `sheet.csv`. The committed sheet
has all 50 pairs graded.

**9c. Compute agreement.**

```bash
.venv/bin/python scripts/human_kappa.py
```

- **In:** `data/human_check/sheet.csv`, `data/human_check/key.csv`, `data/judgments/claude.jsonl`,
  `data/judgments/gemini.jsonl`.
- **Out:** `results/kappa_human.md`.
- **Time:** under 1 s. **Needs:** nothing.

### 10. Figures

```bash
.venv/bin/python scripts/make_figures.py
```

```bash
.venv/bin/python scripts/make_headline_figure.py
```

- **In:** `results/per_query.csv`.
- **Out:** in `results/figures/`: `main_metrics.png`, `redundancy.png`, `by_category.png`,
  `single_vs_multistep.png` (first script) and `headline_ndcg.png` (second script).
- **Time:** about 1 s each. **Needs:** nothing.

### 11. Error analysis

`results/error_analysis.md` and `results/KEY_FINDINGS.md` were written by hand. `KEY_FINDINGS.md` sums up
the tables in `results/`. `error_analysis.md` takes its numbers from `results/per_query.csv` and its
rankings from `compare_runs.py`, which prints and writes nothing.

List the queries whose top 10 differs between two systems:

```bash
.venv/bin/python scripts/compare_runs.py --changed --a hybrid --b rerank_hybrid
```

Show two top 10s side by side, with Claude's grade and group for each tool:

```bash
.venv/bin/python scripts/compare_runs.py --query q17 --a hybrid --b rerank_hybrid
```

- **In:** `runs/<a>.tsv`, `runs/<b>.tsv`, `data/judgments/claude.jsonl`.
- **Time:** under 1 s. **Needs:** nothing.

## Reproduce the report's numbers

Do the Setup above first. This needs no API key and no Docker. It needs network once, for the model.
It uses the committed runs (`runs/`) and judgments (`data/judgments/`). Total time: about 1.5 min.

```bash
.venv/bin/python scripts/evaluate.py
```

```bash
.venv/bin/python scripts/kappa_llm.py
```

```bash
.venv/bin/python scripts/human_kappa.py
```

```bash
.venv/bin/python scripts/make_figures.py
```

```bash
.venv/bin/python scripts/make_headline_figure.py
```

**Check that the output matches.** These scripts overwrite committed files in `results/`, `runs/` and
`data/judgments/`. So git shows any difference:

```bash
git status --short
```

If it prints nothing, every file matches the committed version. In our check (fresh clone, 2026-12-18,
Apple M4 Mac) it printed nothing: every file matched byte for byte, figures included. We did not test a
machine where the model runs on the CPU. If files differ there, compare the numbers in the printed table.

You can also read the table that `evaluate.py` prints. nDCG@10 should be 0.489 for `hybrid` and 0.664 for
`hybrid_rw_ex`.

If git lists a file, see what changed:

```bash
git diff --stat
```

To undo the changes:

```bash
git restore results runs data
```

To also rebuild the runs and the pool from the tool data, run steps 2b and 3 first. Step 2b takes about
3 min, and then `evaluate.py` takes about 10 s, because the embeddings are cached.
