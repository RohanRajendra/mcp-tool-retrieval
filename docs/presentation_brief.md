# Presentation brief: retrieving tools from real MCP servers

**For:** an AI agent that will turn this into slides and a talk script. It has no other context.
**Audience:** classmates and the instructor of an Information Retrieval course. They know BM25, nDCG, and dense retrieval. They may not know MCP.
**Rules for using this brief:** every fact has its source file in [brackets]. Paths are relative to the repo root (https://github.com/RohanRajendra/mcp-tool-retrieval). Items marked **pending** are not done yet; do not fill them in.

---

## 1. Context and motivation

- **MCP in two sentences.** The Model Context Protocol (MCP) is a standard way for an AI agent to connect to outside "servers" that offer tools, such as "read a file", "run a SQL query", or "open a pull request". The agent reads each tool's name, description, and input schema, then decides which tool to call. [docs/grade_contract.md, "Our task"]
- **Agents connect to many servers, and vendors duplicate tools.** Several vendors ship their own filesystem, Git, database, and browser servers, with near-identical tools that are named and described differently. [docs/pitch.md]
  - Real example from our data: moving a file is `move_file` on the reference filesystem server and `move` on the j0hanz filesystem server; commit history is `git_log` on both the reference and the cyanheads Git servers. [data/SELECTION.md, "Examples of cross-vendor duplicates"]
- **Loading every tool costs context and hurts tool choice.** An agent can't load every tool into its prompt, so it must first retrieve a short list of candidates. [docs/pitch.md; docs/grade_contract.md, "Our task"]
- **Prior work:**
  - ToolRet (arXiv 2503.01763): strong IR models perform poorly on tool retrieval, and it uses tools from earlier datasets rather than real MCP servers. [docs/pitch.md]
  - RAG-MCP (arXiv 2505.03275): about prompt bloat when every MCP tool goes into the prompt. [.agents/phase5_presentation_brief.md]
- **Our gap:** a benchmark built from real, live MCP servers, where cross-vendor duplicates and inconsistent descriptions are the core difficulty. Equivalent tools from different vendors all count as relevant. [docs/pitch.md; .agents/00_overview.md]
- **The searcher is an agent, not a person.** It reads the top results and picks tools, so covering every step of a request matters more than one best match, and duplicate tools waste the agent's context. [.agents/00_overview.md]

## 2. Why agent tool retrieval differs from web search

1. **The agent writes the search, not a person.** It can rewrite a request into one search per step before retrieving. (MCP-Zero, arXiv 2506.01056; Re-Invoke, arXiv 2408.01875)
2. **Requests need several tools, so completeness matters.** "Create a branch, commit, and open a PR" needs a tool for each step; one great match is not enough. (COLT, arXiv 2405.16089; Toolshed, arXiv 2410.14594)
3. **Descriptions say what a tool does, not what users ask.** A user says "what's eating up all the space in my downloads folder?", while tools are described in terms like folders, files, and sizes. (Tool2Vec, arXiv 2409.02141; ScaleMCP, arXiv 2505.06416) [example query: data/queries.jsonl, q25]
4. **Duplicates waste the agent's context.** Three vendors' "list tables" tools in the top 10 take three slots for one job. So we also measure redundancy (α-nDCG, redundant-tool count). [docs/grade_contract.md §2, A-; docs/equivalence_rule.md]

## 3. Task and data

### Collection
- **388 tools from 14 MCP servers in 8 categories.** Frozen 2026-12-10, 8:07 pm US Eastern (2026-12-11 01:07 UTC). SHA-256 of `data/tools.jsonl`: `804cdc28…0c04`. [data/FREEZE.md]
- **Tools per category:** containers 164, browser 58, GitHub 48, Git 42, filesystem 30, Postgres 28, fetch 16, docs 2. [data/FREEZE.md]
- **Servers and tool counts** [data/SUMMARY.md]:

| Category | Server | Version | Tools |
|---|---|---|---|
| filesystem | reference (modelcontextprotocol/servers) | 2.3.0 | 16 |
| filesystem | j0hanz/filesystem-mcp | 2.20.0 | 14 |
| git | reference (mcp-server-git) | 2026.11.11 | 14 |
| git | cyanheads/git-mcp-server | 2.15.3 | 28 |
| postgres | YawLabs/postgres-mcp | 0.13.12 | 23 |
| postgres | antonorlov/mcp-postgres-server | 0.3.1 | 5 |
| github | github/github-mcp-server (official) | 2.1.0 | 48 |
| browser | microsoft/playwright-mcp | 0.0.85 | 25 |
| browser | ChromeDevTools/chrome-devtools-mcp | 1.13.0 | 33 |
| fetch | reference (mcp-server-fetch) | 2026.11.11 | 1 |
| fetch | YawLabs/fetch-mcp | 0.8.7 | 15 |
| containers | L337-org/docker-mcp-server | 2.3.0 | 154 |
| containers | ofershap/docker | 1.0.1 | 10 |
| docs | upstash/context7 | 4.9.9 | 2 |

- **How it was collected:** each server ran in a throwaway container with default settings, and we asked it live for its tool list (`tools/list`). We recorded each tool's name, description, and input schema exactly as returned, with versions and image digests pinned. No fallback was needed. [data/SELECTION.md; data/SUMMARY.md; scripts/collect_tools.py]
- **How servers were chosen:** found through the official MCP Registry; active, maintained in 2026, free to run, most-used wins a tie, plus a second vendor per category to get cross-vendor duplicates. [data/SELECTION.md]
- **Added before the freeze (Dec 10):** Context7 (docs lookup, 2 tools) and GitHub's secret-scanning toolset (2 tools), because two sample queries had no fully relevant tool. 384 → 388 tools. [data/SELECTION.md; data/FREEZE.md]

### Queries
- **40 queries**, written **before reading any tool descriptions**, so their wording doesn't copy the tools'. q01–q24 by the user, q25–q40 by Claude. Narratives: q01–q12 by the user, q13–q40 drafted by Claude. [docs/queries.md; data/queries.jsonl]
- **18 of 40 (45%) are multi-step** (2–4 steps); 22 are single-step. [data/queries.jsonl, `steps` field]
- Each query has a narrative (what the user wants; what counts as fully relevant, partial, or not relevant) and a list of plain-language steps. [data/queries.jsonl]
- **Three examples** (narratives copied from data/queries.jsonl):
  1. **q07 (filesystem, 3 steps):** "Find the spending report files and move them to a new folder called expenditure."
     *Narrative:* "The user has spending report files in their project and wants them gathered into a new folder named "expenditure". Steps: find the files by name, create the folder, move each file. A tool that fully does one of these steps is relevant. Browsing folders can find the files, but with extra work."
  2. **q29 (secret scanning, 1 step, everyday wording):** "Has GitHub flagged any leaked passwords or tokens in this repo that nobody has dealt with yet?"
     *Narrative:* "The user wants to know whether GitHub's secret scanning found credentials in their repository that are still unresolved. A tool that lists a repository's secret scanning alerts, filtered to open ones, is fully relevant. Tools that list other security alerts (such as code scanning or dependency alerts) do not answer the question. Searching the code or commit history by hand is a different, weaker check than GitHub's own alerts."
  3. **q28 (Git + GitHub, 3 steps):** "Tag the current commit as v2.1.0 and publish a GitHub release for it with notes from the merged PRs."
     *Narrative:* "The user wants to mark the current commit as version 2.1.0 and publish a release on GitHub whose notes list the merged pull requests. Steps: create the tag, gather the pull requests merged since the last release, then create the release. A tool that fully does one of these steps is relevant; listing tags or past releases helps find where the last release was. Tools that open, review, or merge pull requests do not help."

### Relevance judgments
- **Scale (0–3)** [prompts/judge_rubric.md]:
  - 3: does the request, or one required step of a multi-step request, by itself
  - 2: does it partly, only with extra steps, or looks up something a step needs (such as the user's login)
  - 1: related, but cannot do the request
  - 0: not relevant
- **Equivalence groups:** each tool graded 2 or 3 is labeled with the job(s) it does, named `verb-object` (for example `list-tables`, `move-file`). Tools from any server that can each do the job share the group. A tool that does several jobs gets every group. [docs/equivalence_rule.md]
- **Steps:** each grade-3 tool also lists which step numbers it fully does. This gives "step coverage". [prompts/judge_output_claude.md]
- **Pool:** each system's top 10 is pooled; `hybrid` and `hybrid_rw_ex` are pooled to depth 30 because the reranker reorders their top 30. The judge also scans the full tool list and adds missed relevant tools. [.agents/phase1_runs_and_pool.md; prompts/judge_output_claude.md]
  - Pool size: **1,802 query-tool pairs** over 40 queries (36 to 56 per query, mean 45.0). [data/POOL.md]
  - The systems find different tools: BM25 and dense share only 38% of their top 10 on average, and 32.5% of BM25's top-10 results (27.3% of dense's) appear in no other system's top 10. [data/POOL.md]
- **Judges:**
  - Main: Claude Opus 5.5 (subagents, 5 queries each), grades every pooled pair, adds missed tools, labels groups and steps. Packets are shuffled (seed 13) and show no ranks, scores, or which system found a tool. [.agents/phase2a_judging.md; .agents/status/judge_prompt_ready]
  - Second: Gemini (gemini-3.8-flash) graded all 1,802 pooled pairs with the same rubric, for LLM-vs-LLM weighted kappa. [.agents/phase3_second_judge.md; prompts/judge_output_gemini.md; data/judgments/gemini.jsonl]
  - Human check: 50 pairs hand-graded blind, about 12 per grade, weighted kappa. [docs/grade_contract.md §2, B5]
  - **Judging stats (v2, after the helper re-grade):** 1,912 graded pairs = 1,802 pooled + 110 the judge added (92 at grade 2, 18 at grade 3). Grades 3/2/1/0 = 125 / 235 / 333 / 1,219. 66 distinct equivalence groups. Every query has at least one grade-3 tool. [data/judgments/JUDGING.md; data/judgments/claude.jsonl]
  - **Helper re-grade (v1 → v2):** the first judging run graded helper lookups unevenly, so a targeted re-grade (approved by the user) gave grade 2 to every `git_remote` tool on the 11 queries whose GitHub step needs the current repo's owner/name, and to `get_me` on the 3 queries that need the user's login. 26 rows changed; no grade 3 was lowered. [data/judgments/JUDGING.md, "Helper re-grade"]
  - **Pooling missed relevant tools:** the 110 judge-added tools were outside every system's pooled top 10 (or top 30). Example: for q22 ("Get the README of the psf/requests project on GitHub"), all 13 added tools were missed by every system, including 4 fetch tools graded 3. [data/judgments/JUDGING.md]
  - **One collection gap:** q28 step 3 ("create a GitHub release") has no grade-3 tool; no tool in the collection creates a release. [data/judgments/JUDGING.md]

## 4. Systems

| System | What it is |
|---|---|
| `bm25` | BM25 over tool name + description + input schema |
| `dense` | `BAAI/bge-large-en-v1.5` embeddings over the same text |
| `hybrid` | reciprocal rank fusion (RRF, k = 60) of bm25 and dense |
| `hybrid_rw` | **A. Query rewriting:** Gemini splits the request into one tool request per step; RRF over bm25 and dense lists for the original query and every step query |
| `hybrid_ex` | **B. Tool expansion:** each tool is indexed with 5 Gemini-written example requests; BM25 over text + examples; dense = best match over the tool text and each example |
| `hybrid_rw_ex` | A + B |
| `rerank_hybrid` | duplicate-aware MMR reranker over the hybrid top 30, λ chosen by 5-fold cross-validation |
| `rerank_hybrid_rw_ex` | the same reranker over the hybrid_rw_ex top 30 |

[.agents/00_overview.md, system table]

- **BM25:** keyword ranking over each tool's name, description, and parameter names/descriptions. [docs/grade_contract.md §2, B3]
- **bge-large:** off-the-shelf dense retriever (`BAAI/bge-large-en-v1.5`), run locally. [.agents/00_overview.md; .agents/status/deps_installed]
- **RRF k = 60:** each list gives a tool 1/(60 + rank) points; points are added. [docs/grade_contract.md §2, B+1]
- **Query rewriting (A):** one Gemini call rewrites all 40 queries; the rewriter sees only the query text, never tools. Based on Re-Invoke, Toolshed, MCP-Zero. [.agents/00_overview.md; prompts/rewrite_queries.md]
  - Real rewrite, copied from [data/rewrites.jsonl], for q28 ("Tag the current commit as v2.1.0 and publish a GitHub release for it with notes from the merged PRs"):
    1. "Create Git tag v2.1.0 at current commit"
    2. "Fetch merged pull requests from GitHub"
    3. "Create a GitHub release for v2.1.0 with release notes"
  - The rewrite matches our 3 hand-written steps for q28 one to one. It doesn't always: for q07 (3 steps), Gemini merged "create the folder" and "move the files" into one step query. [data/rewrites.jsonl; data/queries.jsonl]
  - Rewriting all 40 queries took one call and cost $0.006. [.agents/status/rewrites_ready]
- **Tool expansion (B):** Gemini writes 5 short example requests per tool, from the tool's name, description, and parameters only; it never sees our queries. Based on Re-Invoke, Tool2Vec, ScaleMCP. 388 of 388 tools expanded. [.agents/00_overview.md; prompts/expand_tools.md; .agents/status/expansions_ready]
  - Real expansion, copied from [data/expansions.jsonl], for `move` (j0hanz filesystem server):
    - "Rename src/oldComponent.tsx to src/NewComponent.tsx."
    - "Move assets/logo.svg to public/images/logo.svg."
    - "Copy template.json to config.json."
    - "Relocate all files from temp/ to archive/."
    - "Duplicate src/index.ts to src/index.backup.ts."
  - Note: three of the five examples are about copying, which shows this tool overlaps two jobs (move and copy). This is the "partial equivalence" problem in section 5. [data/expansions.jsonl; docs/grade_contract.md §3]
- **MMR reranker:** reorders the base system's top 30, picking each next tool by λ × relevance − (1 − λ) × its highest similarity to tools already picked. Similarity = cosine of the bge tool-text embeddings; it never uses our group labels or the Gemini examples. λ from {0, 0.1, …, 1.0}, chosen by 5-fold cross-validation on α-nDCG@10 (seed 13), so it is never tuned on the queries it is scored on. [.agents/phase2b_eval_code.md; docs/grade_contract.md §2, A1]
- **Metrics:** nDCG@10, Recall@10 (grade ≥ 2), α-nDCG@10 (α = 0.5, over equivalence groups), redundancy count (top-10 relevant tools that repeat a group already shown), step coverage@10 (share of a query's steps covered by a grade-3 tool in the top 10). Significance: paired randomization test. Agreement: weighted Cohen's kappa (linear). [.agents/00_overview.md; .agents/phase2b_eval_code.md]

## 5. Challenges

- **Partial equivalence.** Tools often overlap only partly. Example: `move` (j0hanz) can also copy files, so it overlaps two reference tools, `move_file` and `copy_file`. Fix: a written rule that gives a tool every group it fully does. [docs/grade_contract.md §3; docs/equivalence_rule.md]
- **The collection depends on our choices.**
  - The official reference servers (filesystem, Git, fetch) are not listed in the official MCP Registry, so we added them by hand. [data/SELECTION.md]
  - GitHub's server hides some toolsets by default, including secret scanning; we turned on `secret_protection` before the freeze. [data/SELECTION.md]
  - There was no docs-lookup server, so "look up the Terraform docs" had no fully relevant tool; we added Context7. [data/SELECTION.md]
- **Uneven server sizes.** One Docker server (L337-org) has 154 of 388 tools (40%); the reference fetch server has 1. A few large servers could dominate results, so we also report scores by category. [data/SUMMARY.md; docs/grade_contract.md §3]
- **Misleading descriptions.** GitHub's `search_issues` says it takes natural language, but its code also passes GitHub search filters such as `mentions:` through. Judges grade from the description and must say when a grade depends on unstated behavior. [docs/grade_contract.md §3; prompts/judge_rubric.md]
- **Judging needs judgment calls.** Helper tools were graded unevenly at first (e.g. `get_me`, the user's GitHub login, got grade 2 in some GitHub queries but not others); a targeted re-grade fixed this before the final (v2) results. Two narratives (q03, q04) said "no secret-scanning tool" and "no docs tool", written before those tools were added; they were corrected on 2026-12-10. [docs/queries.md, "Changes"] Descriptions are often unclear, e.g. whether `get_secret_scanning_alert` returns the file and commit (q30). [data/judgments/JUDGING.md]
- **LLM judging and its checks.** Claude is the main judge; Gemini (another company) re-grades the whole pool for weighted kappa; a human grades 50 pairs blind. Judges never see which system ranked a tool, and packets are shuffled. [.agents/00_overview.md; .agents/phase2a_judging.md; docs/grade_contract.md §2]
- **API budget limits.** Gemini is on a paid tier with $5 of credits. All calls go through one gateway with a $3.00 spending cap, a 150-request backstop, a cost check before each call, a usage ledger, and dry runs first. Tool expansion cost $0.23 for 13 requests; query rewriting cost $0.006 for 1 request. Gemini second-judging all 1,802 pool pairs cost $0.77 for 40 requests. Total Gemini spend: **$1.00 of the $3.00 cap** (54 requests). [.agents/00_overview.md, "Gemini budget rules"; data/llm_raw/usage.jsonl; .agents/status/rewrites_ready]
- **Leakage controls.**
  - The query writer never read tool descriptions.
  - The query rewriter sees only query text.
  - The tool expander never sees queries.
  - Judges never see which system ranked a tool.
  [.agents/00_overview.md, "Rules for every agent"]

## 6. Results

Results v2 (after a small re-grade of two helper tools, `git_remote` and `get_me`). All scores use Claude's v2 grades, 1,912 judged pairs, averaged over the 40 queries. Every tool in every system's top 10 was judged (unjudged@10 = 0). p-values: two-sided paired randomization test, 10,000 sign flips, seed 13. [results/summary.md; results/significance.md; results/KEY_FINDINGS.md]

### Main table [results/summary.md]

| System | nDCG@10 | Recall@10 | α-nDCG@10 | redundancy@10 | step cov@10 |
|---|---|---|---|---|---|
| bm25 | 0.381 | 0.264 | 0.350 | 1.150 | 0.608 |
| dense | 0.495 | 0.340 | 0.495 | 1.475 | 0.748 |
| hybrid | 0.489 | 0.346 | 0.456 | 1.525 | 0.767 |
| hybrid_rw | 0.597 | 0.401 | 0.578 | 1.875 | 0.827 |
| hybrid_ex | 0.578 | 0.395 | 0.550 | 1.875 | 0.892 |
| **hybrid_rw_ex** | **0.664** | **0.463** | **0.641** | 2.300 | **0.933** |
| rerank_hybrid | 0.477 | 0.339 | 0.457 | 1.450 | 0.767 |
| rerank_hybrid_rw_ex | 0.657 | 0.462 | 0.639 | 2.300 | 0.933 |

### Significant differences [results/significance.md; results/KEY_FINDINGS.md]
- **Agent-style retrieval is the biggest win.** `hybrid_rw_ex` vs hybrid: nDCG@10 0.664 vs 0.489 (+0.175, p = 0.0001); Recall@10 0.463 vs 0.346 (p = 0.0006); α-nDCG@10 0.641 vs 0.456 (p = 0.0001); step coverage@10 0.933 vs 0.767 (p = 0.0010). It beats hybrid on nDCG@10 for 34 of 40 queries.
- **Each upgrade helps on its own.** Rewriting (`hybrid_rw`): nDCG@10 0.597 (p = 0.0001). Expansion (`hybrid_ex`): 0.578 (p = 0.0010). Expansion helps step coverage most (0.892, p = 0.0090); rewriting's step-coverage gain (0.827) is not significant (p = 0.20).
- **Dense beats BM25, but hybrid adds nothing over dense.** nDCG@10: BM25 0.381, dense 0.495 (p = 0.0025), hybrid 0.489; dense vs hybrid p = 0.80. Hybrid beats BM25 on all four metrics (p ≤ 0.0153).
- **The duplicate-aware reranker does not help.** `rerank_hybrid` vs hybrid: α-nDCG@10 0.457 vs 0.456 (p = 0.99); nDCG@10 0.477 vs 0.489 (p = 0.059). Over `hybrid_rw_ex` it costs a little nDCG@10 (0.657 vs 0.664, p = 0.029) and leaves α-nDCG@10 unchanged (p = 0.42). Cross-validation picked λ = 0.8 in 7 of 10 folds, so it stays close to the base order. [results/rerank_cv.csv]
- **Caveat:** 32 tests, no correction. The nDCG@10 gains of `hybrid_rw`, `hybrid_ex` and `hybrid_rw_ex` over hybrid (p ≤ 0.0010) still hold under Bonferroni (0.05 / 32 ≈ 0.0016). [results/KEY_FINDINGS.md]

### Single-step vs multi-step [results/single_vs_multi.md]

Step coverage@10:

| System | 1-step (22 queries) | 2+ steps (18 queries) |
|---|---|---|
| hybrid | 0.909 | 0.593 |
| hybrid_rw | 0.909 | 0.727 |
| hybrid_ex | 1.000 | 0.759 |
| hybrid_rw_ex | 1.000 | 0.852 |

- On one-step queries, hybrid already covers 0.909. The gap is on multi-step queries: 0.593 → 0.852 with rewriting + expansion.
- nDCG@10 for `hybrid_rw_ex`: 0.651 (1-step) vs 0.681 (2+ steps).

### Redundancy [results/summary.md; results/KEY_FINDINGS.md]
- **Better systems show more relevant duplicates, not fewer.** Redundancy@10: BM25 1.15, hybrid 1.53, `hybrid_rw_ex` 2.30. It counts only tools graded 2 or 3, so finding more relevant tools also means finding more equivalent ones.
- The reranker removes few: hybrid 1.53 → 1.45; `hybrid_rw_ex` 2.30 → 2.30.

### By category (nDCG@10, hybrid → hybrid_rw_ex) [results/by_category.md]
- Biggest gains: filesystem 0.288 → 0.612 (9 queries); fetch 0.331 → 0.548 (5 queries). Plain hybrid often fills these top 10s with Docker tools that share words like "config", "port" or "space". [results/KEY_FINDINGS.md]
- Categories have 2 to 11 queries each (docs and secret scanning have 2), so treat these as hints.

### LLM-vs-LLM agreement (Claude vs Gemini) [results/kappa_llm.md]
- Weighted kappa (linear): **0.792** on the contract sample (100 pairs, 25 per Claude grade); **0.789** on all 1,802 pairs both graded.
- All pairs: exact match 84.9%, within ±1 99.3%.
- Most disagreements: Claude 1, Gemini 0 (192 of 1,802 pairs). On grade 3 they agree almost fully (104 of 107 Claude-3 pairs got 3 from Gemini).
- Human check: **pending** (50-pair blind sheet in `data/human_check/sheet.csv`, redrawn from the v2 judgments). [results/KEY_FINDINGS.md]

### Two error-analysis examples [results/error_analysis.md]
1. **Rewriting fixes a word trap: q39** ("Keep clicking 'Load more' on this page until every comment is showing, then give me all the comments"). Hybrid matched "comment" to GitHub: 7 of its top 10 are grade-0 GitHub comment tools. The rewrites name the steps in browser terms, which brought in `playwright::browser_click` (grade 3) and two grade-2 browser tools. nDCG@10 0.118 → 0.514 (`hybrid_rw`).
2. **The reranker removes a useful duplicate: q17** ("What's different between my feature branch and main?"). Two servers each have a `git_diff` that does the job (grade 3, same group). The reranker moved the second one from rank 2 to rank 4, and grade-0/1 tools moved up. nDCG@10 0.661 → 0.581. Its similarity comes from tool-text embeddings, so it can't tell a useful equivalent tool from a useless one; it helps only when the base top 10 is mostly wrong (e.g. q14, where it let the only relevant tool into rank 10).

### What changed from v1 to v2 [results/KEY_FINDINGS.md, "v1 → v2"]
- The re-grade changed 26 judgment rows (mostly `git_remote` now grade 2 on 11 GitHub queries). The runs did not change.
- Every system scores slightly lower (nDCG@10 −0.005 to −0.009), because `git_remote` is now relevant but rarely retrieved. No conclusion changes.

### Figures (all exist; regenerated for v2)
The image files are in `results/figures/`. Give them to the slides agent with this brief. The paths below are relative to `docs/`. How to read each one: `docs/RESULT_INTUITION.md`.

**Headline (slide-ready): `results/figures/headline_ndcg.png`.** nDCG@10 for the six retrieval systems. Hybrid (blue) is the baseline; agent-style `hybrid_rw_ex` (orange) is the winner, +0.175, p = 0.0001. Rerankers are left out. [scripts/make_headline_figure.py]

![nDCG@10 by retrieval system](../results/figures/headline_ndcg.png)

**1. `results/figures/main_metrics.png`.** nDCG@10, Recall@10, α-nDCG@10 and step coverage@10 for all 8 systems, with standard-error bars. Detailed backup for the headline.

![Retrieval quality by system](../results/figures/main_metrics.png)

**2. `results/figures/single_vs_multistep.png`.** nDCG@10 and step coverage for 1-step vs multi-step queries (hybrid, hybrid_rw, hybrid_rw_ex). Multi-step step coverage: 0.593 → 0.727 → 0.852.

![Single-step vs multi-step](../results/figures/single_vs_multistep.png)

**3. `results/figures/by_category.png`.** nDCG@10 per category for bm25, hybrid and hybrid_rw_ex. Biggest gains in filesystem and fetch; 2–11 queries per category.

![nDCG@10 by category](../results/figures/by_category.png)

**4. `results/figures/redundancy.png`.** Mean redundant tools in the top 10, per system. Better systems show more relevant duplicates, and the reranker removes few.

![Redundant tools in the top 10](../results/figures/redundancy.png)

[.agents/phase2b_eval_code.md, figure spec]

## 7. Takeaways and next steps

- **Takeaway 1:** for an agent searching tools, letting an LLM rewrite the request into steps and expanding tools with example requests beats classic retrieval by a wide margin (nDCG@10 +0.175 over hybrid). [results/summary.md; results/significance.md]
- **Takeaway 2:** duplicate removal by text similarity doesn't work here: similar-looking tools are often the useful equivalents. A reranker would need to know which job each tool does, not just how alike their texts are. [results/error_analysis.md]
- **Takeaway 3:** two LLM judges from different companies agree well (kappa 0.79), so LLM judging is a usable start, but it still needs a human check. [results/kappa_llm.md]
- **Left for the report (due Dec 15):** [.agents/00_overview.md; results/KEY_FINDINGS.md]
  - Human check: grade the 50-pair blind sheet, then compute human-vs-LLM kappa (pending).
  - Fuller error analysis (the contract asks for at least 10 queries where the reranker changes the top 10; `error_analysis.md` covers 11 reranker queries plus 5 rewriting/expansion queries).
  - Note the q03/q04 narrative fix (2026-12-10) and the helper-tool re-grade (v1 → v2). [docs/queries.md; data/judgments/JUDGING.md]
  - Fix the one collection gap (no tool creates a GitHub release) or report it.

## 8. Suggested slide flow

A suggestion only; the slides agent decides.

1. **Title:** Finding the right tool among 388 real MCP tools.
2. **The problem:** agents connect to many MCP servers; vendors ship near-identical tools; you can't load them all.
3. **Why it's not web search:** the agent writes the search, requests have several steps, descriptions don't match user words, duplicates waste context.
4. **Data:** 14 live servers, 388 tools, 40 queries (18 multi-step), 0–3 grades with equivalence groups, 1,912 judged pairs.
5. **Systems:** BM25, dense, hybrid → + query rewriting, + tool expansion → duplicate-aware reranker (show the real rewrite and expansion examples).
6. **Main result:** `hybrid_rw_ex` nDCG@10 0.664 vs hybrid 0.489 (headline_ndcg.png; main_metrics.png as backup).
7. **Multi-step queries:** step coverage 0.593 → 0.852 (single_vs_multistep.png).
8. **The reranker didn't help, and why:** q17 example; redundancy rises with quality (redundancy.png).
9. **Can we trust the judges?** Claude vs Gemini kappa 0.79; human check pending.
10. **Takeaways and next steps.**

## 9. Sources

- ToolRet: arXiv 2503.01763
- RAG-MCP: arXiv 2505.03275
- MCP-Zero: arXiv 2506.01056
- Re-Invoke: arXiv 2408.01875
- COLT: arXiv 2405.16089
- Toolshed: arXiv 2410.14594
- Tool2Vec: arXiv 2409.02141
- ScaleMCP: arXiv 2505.06416
- Repo: https://github.com/RohanRajendra/mcp-tool-retrieval
