# Single-step vs multi-step queries

| system | queries | n | nDCG@10 | Recall@10 | α-nDCG@10 | step cov@10 |
|---|---|---|---|---|---|---|
| bm25 | 1 step | 22 | 0.382 | 0.273 | 0.356 | 0.636 |
| bm25 | 2+ steps | 18 | 0.381 | 0.252 | 0.343 | 0.574 |
| dense | 1 step | 22 | 0.487 | 0.354 | 0.498 | 0.864 |
| dense | 2+ steps | 18 | 0.506 | 0.323 | 0.492 | 0.606 |
| hybrid | 1 step | 22 | 0.485 | 0.375 | 0.455 | 0.909 |
| hybrid | 2+ steps | 18 | 0.495 | 0.309 | 0.458 | 0.593 |
| hybrid_rw | 1 step | 22 | 0.575 | 0.396 | 0.561 | 0.909 |
| hybrid_rw | 2+ steps | 18 | 0.623 | 0.408 | 0.599 | 0.727 |
| hybrid_ex | 1 step | 22 | 0.563 | 0.386 | 0.546 | 1.000 |
| hybrid_ex | 2+ steps | 18 | 0.596 | 0.407 | 0.555 | 0.759 |
| hybrid_rw_ex | 1 step | 22 | 0.651 | 0.442 | 0.649 | 1.000 |
| hybrid_rw_ex | 2+ steps | 18 | 0.681 | 0.489 | 0.631 | 0.852 |
| rerank_hybrid | 1 step | 22 | 0.473 | 0.358 | 0.450 | 0.909 |
| rerank_hybrid | 2+ steps | 18 | 0.482 | 0.315 | 0.464 | 0.593 |
| rerank_hybrid_rw_ex | 1 step | 22 | 0.641 | 0.441 | 0.646 | 1.000 |
| rerank_hybrid_rw_ex | 2+ steps | 18 | 0.678 | 0.489 | 0.630 | 0.852 |
