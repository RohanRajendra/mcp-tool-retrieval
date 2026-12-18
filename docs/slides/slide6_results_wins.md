# Slide 6: Results: what worked
**Time:** ~25 s

## Say this
Here's the main result. The score is nDCG at 10: from zero to one, higher when the right tools sit near the top of the list. Plain hybrid search scores 0.49. With both upgrades, it's 0.66. That gain is significant, and it's better on 34 of the 40 requests.

## Key numbers
- nDCG@10, mean over 40 queries (results/summary.md): BM25 0.381 · dense 0.495 · hybrid 0.489 · + rewriting 0.597 · + expansion 0.578 · + both 0.664
- + both vs hybrid: +0.175, p = 0.0001 (two-sided paired randomization test, 10,000 sign flips, seed 13) (results/significance.md)
- Better than hybrid on 34 of 40 queries, worse on 6 (results/KEY_FINDINGS.md; results/error_analysis.md)
- Each upgrade alone is also significant: rewriting p = 0.0001, expansion p = 0.0010 (results/significance.md)

## Transition
So why does it work?

## If asked (optional)
- Q: What is nDCG@10 in plain words? A: It scores the top 10 results from 0 to 1. A tool counts more if it has a higher grade and sits higher in the list. 1 means the best possible top 10.
- Q: You ran many tests. Could this be luck? A: We ran 32 tests with no correction. The three nDCG gains over hybrid (rewriting, expansion, both) have p ≤ 0.0010, which still passes a strict Bonferroni cut-off (0.05 / 32 ≈ 0.0016).
- Q: Why is the figure blue and orange? A: It's the original output from the analysis, shown unedited. Blue is the hybrid baseline and orange is the best agent-style system.
