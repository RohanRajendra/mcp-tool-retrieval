# Single-step vs multi-step queries

| system | queries | n | nDCG@10 | Recall@10 | α-nDCG@10 | step cov@10 |
|---|---|---|---|---|---|---|
| bm25 | 1 step | 22 | 0.390 | 0.302 | 0.400 | 0.636 |
| bm25 | 2+ steps | 18 | 0.384 | 0.267 | 0.356 | 0.574 |
| dense | 1 step | 22 | 0.494 | 0.382 | 0.547 | 0.864 |
| dense | 2+ steps | 18 | 0.511 | 0.337 | 0.507 | 0.606 |
| hybrid | 1 step | 22 | 0.492 | 0.403 | 0.500 | 0.909 |
| hybrid | 2+ steps | 18 | 0.499 | 0.324 | 0.471 | 0.593 |
| hybrid_rw | 1 step | 22 | 0.581 | 0.424 | 0.603 | 0.909 |
| hybrid_rw | 2+ steps | 18 | 0.628 | 0.423 | 0.616 | 0.727 |
| hybrid_ex | 1 step | 22 | 0.574 | 0.423 | 0.603 | 1.000 |
| hybrid_ex | 2+ steps | 18 | 0.600 | 0.423 | 0.569 | 0.759 |
| hybrid_rw_ex | 1 step | 22 | 0.663 | 0.478 | 0.709 | 1.000 |
| hybrid_rw_ex | 2+ steps | 18 | 0.686 | 0.503 | 0.649 | 0.852 |
| rerank_hybrid | 1 step | 22 | 0.485 | 0.404 | 0.502 | 0.955 |
| rerank_hybrid | 2+ steps | 18 | 0.486 | 0.326 | 0.470 | 0.593 |
| rerank_hybrid_rw_ex | 1 step | 22 | 0.652 | 0.478 | 0.706 | 1.000 |
| rerank_hybrid_rw_ex | 2+ steps | 18 | 0.683 | 0.503 | 0.648 | 0.852 |
