# Paired randomization tests

Two-sided, 10000 sign flips, seed 13. Raw p-values; * marks p < 0.05. We run 32 tests here without correcting for multiple comparisons, so a few p < 0.05 results could be chance.

| comparison | metric | n | mean A | mean B | A − B | p |
|---|---|---|---|---|---|---|
| bm25 vs dense | ndcg@10 | 40 | 0.381 | 0.495 | -0.114 | 0.0025 * |
| bm25 vs dense | recall@10 | 40 | 0.264 | 0.340 | -0.076 | 0.0103 * |
| bm25 vs dense | alpha_ndcg@10 | 40 | 0.350 | 0.495 | -0.145 | 0.0017 * |
| bm25 vs dense | step_coverage@10 | 40 | 0.608 | 0.748 | -0.140 | 0.0548 |
| bm25 vs hybrid | ndcg@10 | 40 | 0.381 | 0.489 | -0.108 | 0.0001 * |
| bm25 vs hybrid | recall@10 | 40 | 0.264 | 0.346 | -0.082 | 0.0002 * |
| bm25 vs hybrid | alpha_ndcg@10 | 40 | 0.350 | 0.456 | -0.106 | 0.0002 * |
| bm25 vs hybrid | step_coverage@10 | 40 | 0.608 | 0.767 | -0.158 | 0.0153 * |
| dense vs hybrid | ndcg@10 | 40 | 0.495 | 0.489 | 0.006 | 0.7969 |
| dense vs hybrid | recall@10 | 40 | 0.340 | 0.346 | -0.006 | 0.8020 |
| dense vs hybrid | alpha_ndcg@10 | 40 | 0.495 | 0.456 | 0.039 | 0.1987 |
| dense vs hybrid | step_coverage@10 | 40 | 0.748 | 0.767 | -0.019 | 0.8135 |
| hybrid vs hybrid_rw | ndcg@10 | 40 | 0.489 | 0.597 | -0.107 | 0.0001 * |
| hybrid vs hybrid_rw | recall@10 | 40 | 0.346 | 0.401 | -0.056 | 0.0067 * |
| hybrid vs hybrid_rw | alpha_ndcg@10 | 40 | 0.456 | 0.578 | -0.121 | 0.0001 * |
| hybrid vs hybrid_rw | step_coverage@10 | 40 | 0.767 | 0.827 | -0.060 | 0.2011 |
| hybrid vs hybrid_ex | ndcg@10 | 40 | 0.489 | 0.578 | -0.088 | 0.0010 * |
| hybrid vs hybrid_ex | recall@10 | 40 | 0.346 | 0.395 | -0.050 | 0.0904 |
| hybrid vs hybrid_ex | alpha_ndcg@10 | 40 | 0.456 | 0.550 | -0.094 | 0.0102 * |
| hybrid vs hybrid_ex | step_coverage@10 | 40 | 0.767 | 0.892 | -0.125 | 0.0090 * |
| hybrid vs hybrid_rw_ex | ndcg@10 | 40 | 0.489 | 0.664 | -0.175 | 0.0001 * |
| hybrid vs hybrid_rw_ex | recall@10 | 40 | 0.346 | 0.463 | -0.117 | 0.0006 * |
| hybrid vs hybrid_rw_ex | alpha_ndcg@10 | 40 | 0.456 | 0.641 | -0.185 | 0.0001 * |
| hybrid vs hybrid_rw_ex | step_coverage@10 | 40 | 0.767 | 0.933 | -0.167 | 0.0010 * |
| rerank_hybrid vs hybrid | ndcg@10 | 40 | 0.477 | 0.489 | -0.012 | 0.0590 |
| rerank_hybrid vs hybrid | recall@10 | 40 | 0.339 | 0.346 | -0.007 | 0.6261 |
| rerank_hybrid vs hybrid | alpha_ndcg@10 | 40 | 0.457 | 0.456 | 0.000 | 0.9936 |
| rerank_hybrid vs hybrid | step_coverage@10 | 40 | 0.767 | 0.767 | 0.000 | 1.0000 |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | ndcg@10 | 40 | 0.657 | 0.664 | -0.007 | 0.0294 * |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | recall@10 | 40 | 0.462 | 0.463 | -0.000 | 1.0000 |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | alpha_ndcg@10 | 40 | 0.639 | 0.641 | -0.002 | 0.4162 |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | step_coverage@10 | 40 | 0.933 | 0.933 | 0.000 | 1.0000 |
