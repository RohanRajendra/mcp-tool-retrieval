# Summary (40 queries, Claude judgments)

Means over queries. Redundancy@10 = mean count of top-10 tools that repeat a job already shown. Unjudged@10 = total unjudged tools in all top 10s (should be 0).

Recall@10 leaves out 0 queries with no tool graded 2 or 3.

| system | nDCG@10 | Recall@10 | α-nDCG@10 | redundancy@10 | step cov@10 | unjudged@10 |
|---|---|---|---|---|---|---|
| bm25 | 0.387 | 0.287 | 0.380 | 1.150 | 0.608 | 0 |
| dense | 0.502 | 0.362 | 0.529 | 1.475 | 0.748 | 0 |
| hybrid | 0.495 | 0.368 | 0.486 | 1.525 | 0.767 | 0 |
| hybrid_rw | 0.602 | 0.423 | 0.609 | 1.875 | 0.827 | 0 |
| hybrid_ex | 0.586 | 0.423 | 0.588 | 1.875 | 0.892 | 0 |
| hybrid_rw_ex | 0.673 | 0.490 | 0.682 | 2.300 | 0.933 | 0 |
| rerank_hybrid | 0.485 | 0.369 | 0.488 | 1.475 | 0.792 | 0 |
| rerank_hybrid_rw_ex | 0.666 | 0.489 | 0.680 | 2.300 | 0.933 | 0 |
