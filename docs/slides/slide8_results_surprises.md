# Slide 8: Results: what didn't work
**Time:** ~30 s

## Say this
Now the surprise. I expected duplicates to be a problem, so I built a reranker that pushes look-alike tools down. It didn't help. The best system actually shows more duplicates, and they're all relevant: the same job, often from different vendors. Here, two Git servers each have a `git_diff` that does the job. The reranker pushed one below tools that don't help. Similar text often just means another right answer.

## Key numbers
- Reranker on hybrid: α-nDCG@10 0.457 vs 0.456, p = 0.99; nDCG@10 0.477 vs 0.489, p = 0.059 (results/significance.md)
- Reranker on both upgrades: nDCG@10 0.657 vs 0.664, p = 0.029 (a small loss); α-nDCG@10 unchanged, p = 0.42 (results/significance.md)
- Redundancy@10 (relevant tools in the top 10 that repeat a job already shown): BM25 1.150 · hybrid 1.525 · both upgrades 2.300 · reranker on hybrid 1.450 · reranker on both 2.300 (results/summary.md)
- q17: the second `git_diff` (cyanheads Git server) moved from rank 2 to rank 4; nDCG@10 0.661 → 0.581 (runs/hybrid.tsv, runs/rerank_hybrid.tsv; results/error_analysis.md)
- Cross-validation picked λ = 0.8 in 7 of 10 folds, so the reranker stays close to the original order (results/KEY_FINDINGS.md; results/rerank_cv.csv)

## Transition
So, what does this mean, and what's left?

## If asked (optional)
- Q: How does the reranker work? A: It's MMR (maximal marginal relevance). It picks the next tool by balancing how relevant it looks against how similar it is to tools already picked. Similarity is the cosine of the tool-text embeddings. It never sees our job labels.
- Q: Does it ever help? A: Yes, when the original top 10 is mostly wrong (q13, q14, q25, q37): pushing down look-alike tools from one wrong server makes room for a useful one. When the top 10 is mostly right (q17, q28, q34), it swaps useful tools out. Over both upgrades, nDCG went up for 12 queries and down for 18 (results/error_analysis.md).
- Q: Any other surprise? A: Hybrid search (BM25 + dense) adds nothing over dense alone: nDCG@10 0.489 vs 0.495, p = 0.80. Dense does beat BM25 (0.495 vs 0.381, p = 0.0025) (results/significance.md).
