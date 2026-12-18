# Slide 7: Results: why it worked
**Time:** ~30 s

## Say this
Why does it work? First, steps. On multi-step requests, the old system found a tool for 59% of the steps. With both upgrades, it's 85%. Second, wording. Take "What's inside the config folder of my project?" Plain search returned nine Docker tools in its top 10, and none of them helped. With the upgrades, the top three were folder-listing tools.

## Key numbers
- Step coverage@10 on 2+ step queries (18 queries): hybrid 0.593 · + rewriting 0.727 · + both 0.852 (results/single_vs_multi.md)
- On 1-step queries hybrid already covers 0.909; + both reaches 1.000 (results/single_vs_multi.md)
- q13, hybrid top 10: nine grade-0 Docker tools; the one useful tool, `filesystem-mcp::list` (grade 3), was at rank 6 (runs/hybrid.tsv; data/judgments/claude.jsonl)
- q13, + both: top 3 = `list_directory` (2), `directory_tree` (3), `list` (3); nDCG@10 0.113 → 0.722 (runs/hybrid_rw_ex.tsv; results/error_analysis.md)
- Filesystem requests overall, nDCG@10: hybrid 0.288 → + both 0.612 (9 queries) (results/by_category.md)

## Transition
But one thing didn't go as expected.

## If asked (optional)
- Q: Which upgrade matters more? A: Each helps on its own. For file requests, expansion alone gets 0.525 vs rewriting alone 0.418. For steps covered on multi-step requests, expansion alone gets 0.759 vs rewriting alone 0.727. Both together are best (results/by_category.md; results/single_vs_multi.md).
- Q: Why did plain search pick Docker tools? A: The Docker server is huge (154 of 388 tools) and many of its tools mention words like "config", "port", or "space", so keyword and meaning matches pull them in (results/KEY_FINDINGS.md; data/SUMMARY.md).
- Q: What does step coverage mean? A: The share of a request's steps that have at least one grade-3 tool in the top 10.
- Q: Did the upgrades ever hurt? A: Yes, on 6 of 40 requests. Example q24 ("Restart the api container and show me its logs"): rewriting pushed out the restart tool, and nDCG@10 fell 0.889 → 0.761 (results/error_analysis.md).
