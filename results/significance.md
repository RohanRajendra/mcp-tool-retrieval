# Paired randomization tests

Two-sided, 10000 sign flips, seed 13. Raw p-values; * marks p < 0.05. We run 32 tests here without correcting for multiple comparisons, so a few p < 0.05 results could be chance.

| comparison | metric | n | mean A | mean B | A − B | p |
|---|---|---|---|---|---|---|
| bm25 vs dense | ndcg@10 | 40 | 0.387 | 0.502 | -0.114 | 0.0024 * |
| bm25 vs dense | recall@10 | 40 | 0.287 | 0.362 | -0.075 | 0.0105 * |
| bm25 vs dense | alpha_ndcg@10 | 40 | 0.380 | 0.529 | -0.149 | 0.0018 * |
| bm25 vs dense | step_coverage@10 | 40 | 0.608 | 0.748 | -0.140 | 0.0548 |
| bm25 vs hybrid | ndcg@10 | 40 | 0.387 | 0.495 | -0.108 | 0.0001 * |
| bm25 vs hybrid | recall@10 | 40 | 0.287 | 0.368 | -0.081 | 0.0002 * |
| bm25 vs hybrid | alpha_ndcg@10 | 40 | 0.380 | 0.486 | -0.106 | 0.0003 * |
| bm25 vs hybrid | step_coverage@10 | 40 | 0.608 | 0.767 | -0.158 | 0.0153 * |
| dense vs hybrid | ndcg@10 | 40 | 0.502 | 0.495 | 0.007 | 0.7836 |
| dense vs hybrid | recall@10 | 40 | 0.362 | 0.368 | -0.006 | 0.7908 |
| dense vs hybrid | alpha_ndcg@10 | 40 | 0.529 | 0.486 | 0.042 | 0.1946 |
| dense vs hybrid | step_coverage@10 | 40 | 0.748 | 0.767 | -0.019 | 0.8135 |
| hybrid vs hybrid_rw | ndcg@10 | 40 | 0.495 | 0.602 | -0.107 | 0.0001 * |
| hybrid vs hybrid_rw | recall@10 | 40 | 0.368 | 0.423 | -0.056 | 0.0067 * |
| hybrid vs hybrid_rw | alpha_ndcg@10 | 40 | 0.486 | 0.609 | -0.123 | 0.0001 * |
| hybrid vs hybrid_rw | step_coverage@10 | 40 | 0.767 | 0.827 | -0.060 | 0.2011 |
| hybrid vs hybrid_ex | ndcg@10 | 40 | 0.495 | 0.586 | -0.091 | 0.0007 * |
| hybrid vs hybrid_ex | recall@10 | 40 | 0.368 | 0.423 | -0.055 | 0.0632 |
| hybrid vs hybrid_ex | alpha_ndcg@10 | 40 | 0.486 | 0.588 | -0.101 | 0.0068 * |
| hybrid vs hybrid_ex | step_coverage@10 | 40 | 0.767 | 0.892 | -0.125 | 0.0090 * |
| hybrid vs hybrid_rw_ex | ndcg@10 | 40 | 0.495 | 0.673 | -0.178 | 0.0001 * |
| hybrid vs hybrid_rw_ex | recall@10 | 40 | 0.368 | 0.490 | -0.122 | 0.0005 * |
| hybrid vs hybrid_rw_ex | alpha_ndcg@10 | 40 | 0.486 | 0.682 | -0.196 | 0.0001 * |
| hybrid vs hybrid_rw_ex | step_coverage@10 | 40 | 0.767 | 0.933 | -0.167 | 0.0010 * |
| rerank_hybrid vs hybrid | ndcg@10 | 40 | 0.485 | 0.495 | -0.010 | 0.0791 |
| rerank_hybrid vs hybrid | recall@10 | 40 | 0.369 | 0.368 | 0.001 | 0.7459 |
| rerank_hybrid vs hybrid | alpha_ndcg@10 | 40 | 0.488 | 0.486 | 0.001 | 0.8491 |
| rerank_hybrid vs hybrid | step_coverage@10 | 40 | 0.792 | 0.767 | 0.025 | 1.0000 |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | ndcg@10 | 40 | 0.666 | 0.673 | -0.007 | 0.0271 * |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | recall@10 | 40 | 0.489 | 0.490 | -0.000 | 1.0000 |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | alpha_ndcg@10 | 40 | 0.680 | 0.682 | -0.002 | 0.4008 |
| rerank_hybrid_rw_ex vs hybrid_rw_ex | step_coverage@10 | 40 | 0.933 | 0.933 | 0.000 | 1.0000 |
