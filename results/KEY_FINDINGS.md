# Key findings

40 queries, 388 tools from 14 servers, 1,902 judged pairs (Claude). Means over queries; p-values come from two-sided paired randomization tests (10,000 sign flips, seed 13). Full tables: `summary.md`, `significance.md`.

- **Agent-style retrieval is the biggest win.** `hybrid_rw_ex` (query rewriting + tool expansion) has the best nDCG@10: 0.673, vs 0.495 for hybrid (+0.178, p = 0.0001). It also has the best Recall@10 (0.490 vs 0.368, p = 0.0005), α-nDCG@10 (0.682 vs 0.486, p = 0.0001) and step coverage@10 (0.933 vs 0.767, p = 0.0010). It beats hybrid on nDCG@10 for 34 of 40 queries.
- **Each upgrade helps on its own.** Query rewriting (`hybrid_rw`) raises nDCG@10 to 0.602 (p = 0.0001). Tool expansion (`hybrid_ex`) raises it to 0.586 (p = 0.0007). Expansion helps step coverage most (0.892 vs 0.767, p = 0.0090). Rewriting's step-coverage gain (0.827) is not significant (p = 0.20).
- **Rewriting helps most on multi-step queries.** On the 18 queries with 2+ steps, step coverage@10 goes from 0.593 (hybrid) to 0.727 (`hybrid_rw`) to 0.852 (`hybrid_rw_ex`). On the 22 one-step queries, hybrid already covers 0.909 (`single_vs_multi.md`).
- **Dense beats BM25, but hybrid adds nothing over dense.** nDCG@10: BM25 0.387, dense 0.502 (p = 0.0024), hybrid 0.495. Dense vs hybrid: p = 0.78 for nDCG@10 and p = 0.79 for Recall@10. Hybrid's gain over BM25 is significant on all four metrics (p ≤ 0.0153).
- **The duplicate-aware reranker does not help.** `rerank_hybrid` vs hybrid: α-nDCG@10 0.488 vs 0.486 (p = 0.85), nDCG@10 0.485 vs 0.495 (p = 0.079). Over `hybrid_rw_ex`, it costs a little nDCG@10 (0.666 vs 0.673, p = 0.027) and leaves α-nDCG@10 unchanged (p = 0.40). Cross-validation chose λ = 0.8 in 8 of 10 folds, so the reranker stays close to the base order. Text-embedding similarity can't tell a useful equivalent tool from a useless tool on the same server (`error_analysis.md`).
- **Better systems show more relevant duplicates, not fewer.** Redundancy@10 rises with quality: BM25 1.15, hybrid 1.53, `hybrid_rw_ex` 2.30. Redundancy counts only tools graded 2 or 3, so a system that finds more relevant tools also finds more equivalent ones. The reranker removes few of them (hybrid 1.53 → 1.48; `hybrid_rw_ex` 2.30 → 2.30).
- **Filesystem and fetch queries gain the most.** nDCG@10 from hybrid to `hybrid_rw_ex`: filesystem 0.288 → 0.612 (9 queries), fetch 0.331 → 0.548 (5 queries). Plain hybrid often fills these top 10s with Docker tools that share words like "config", "port" or "space" (`by_category.md`).
- **The two LLM judges agree well.** Weighted kappa (linear) between Claude and Gemini is 0.776 on the contract sample (100 pairs, 25 per Claude grade) and 0.790 on all 1,802 pairs both graded. Exact match is 84.9% and within ±1 is 99.3% (all pairs). Most disagreements are Claude 1 vs Gemini 0 (192 of 1,802 pairs; `kappa_llm.md`).

## Caveats

- **The human check is pending.** The 50-pair blind sheet is in `data/human_check/sheet.csv`. Human vs LLM kappa is not yet known.
- **The judges are LLMs.** Every grade used for scoring is Claude's. Gemini re-graded only the 1,802 pool pairs, not the 100 tools Claude added. Gemini mostly grades lower at the 0–1 boundary (Claude 1, Gemini 0).
- **Only 40 queries.** Per-category results rest on 2–11 queries each (docs and secret scanning have 2 each), so treat them as hints.
- **Server sizes are uneven.** One Docker server has 154 of the 388 tools (40%). Two servers have 1–2 tools. Large servers fill top 10s on word overlap, which shapes both the baseline failures and the reranker's behavior.
- **Many tests.** `significance.md` reports 32 raw p-values without correction, so one or two p < 0.05 results could be chance. The nDCG@10 gains of `hybrid_rw`, `hybrid_ex` and `hybrid_rw_ex` over hybrid (p ≤ 0.0007) still hold under a Bonferroni correction (0.05 / 32 ≈ 0.0016). With 10,000 flips, the smallest p the test can report is 0.0001.
- **Gemini plays two roles.** Gemini wrote the expansions and the rewrites, and Gemini is also the second judge. The scoring uses Claude's grades, so this does not affect the system comparison.
