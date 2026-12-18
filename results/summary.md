# Summary (40 queries, Claude judgments)

Means over queries. Redundancy@10 = mean count of top-10 tools that repeat a job already shown. Unjudged@10 = total unjudged tools in all top 10s (should be 0).

Recall@10 leaves out 0 queries with no tool graded 2 or 3.

| system | nDCG@10 | Recall@10 | α-nDCG@10 | redundancy@10 | step cov@10 | unjudged@10 |
|---|---|---|---|---|---|---|
| bm25 | 0.381 | 0.264 | 0.350 | 1.150 | 0.608 | 0 |
| dense | 0.495 | 0.340 | 0.495 | 1.475 | 0.748 | 0 |
| hybrid | 0.489 | 0.346 | 0.456 | 1.525 | 0.767 | 0 |
| hybrid_rw | 0.597 | 0.401 | 0.578 | 1.875 | 0.827 | 0 |
| hybrid_ex | 0.578 | 0.395 | 0.550 | 1.875 | 0.892 | 0 |
| hybrid_rw_ex | 0.664 | 0.463 | 0.641 | 2.300 | 0.933 | 0 |
| rerank_hybrid | 0.477 | 0.339 | 0.457 | 1.450 | 0.767 | 0 |
| rerank_hybrid_rw_ex | 0.657 | 0.462 | 0.639 | 2.300 | 0.933 | 0 |
