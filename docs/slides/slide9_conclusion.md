# Slide 9: Conclusion
**Time:** ~35 s

## Say this
So, back to my question. Classic retrieval struggles because an agent's search is different: requests have steps, and tools don't use the user's words. Letting the agent rewrite the request, and giving each tool example requests, fixed much of that. Removing duplicates by text didn't. It needs to know what job each tool does. Two AI judges agreed well, but I still need my own check on 50 blind pairs before the report. Next, I'd build a reranker that knows each tool's job. Thank you.

## Key numbers
- nDCG@10: hybrid 0.489 → both upgrades 0.664, +0.175, p = 0.0001 (results/summary.md; results/significance.md)
- Judge agreement, Claude vs Gemini: weighted kappa 0.79 (0.792 on the 100-pair sample, 0.789 on all 1,802 pairs) (results/kappa_llm.md)
- Human check: 50-pair blind sheet in data/human_check/sheet.csv, not yet graded (0 of 50 on Dec 10)
- One Docker server (L337-org) holds 154 of 388 tools (data/SUMMARY.md)

## Transition
None (end of talk). Open for questions.

## If asked (optional)
- Q: Why does the human check matter if two AI judges agree? A: Two AI models can share the same blind spots. A blind human check on 50 pairs (about 12 per grade) tells us whether the AI grades match a person's.
- Q: What's a "reranker that knows each tool's job"? A: Instead of comparing tool text, it would group tools by the job they do (like "diff two branches") and keep one useful tool per job before adding more, without pushing a right answer below wrong ones.
- Q: Any gaps in the data? A: Yes. No tool in the collection creates a GitHub release, so step 3 of q28 can't be fully covered by any system (data/judgments/JUDGING.md).
- Q: What are the limits? A: The grades come from LLM judges (the human check is still to come). There are only 40 requests, and some categories have just 2 of them. One Docker server holds 154 of the 388 tools, which can crowd results; that's why the results are also reported by category.
