# How to read the results

Numbers come from `results/summary.md`, `results/significance.md`, `results/single_vs_multi.md`, `results/by_category.md` and `results/kappa_llm.md` (v2 judgments, Dec 10, 2026). Figures are in `results/figures/`.

## How to read the numbers
Each number is an average over the 40 queries, from 0 to 1. Higher is better.

| Metric | The question it answers |
|---|---|
| **nDCG@10** | How good is the top 10, with the best tools near the top? 0.66 means about two-thirds of a perfect top 10. |
| **Recall@10** | Of all tools that can do the job, how many made the top 10? It looks low partly because some queries have more than 10 relevant tools (vendor duplicates), so 1.0 isn't reachable for those. |
| **α-nDCG@10** | Like nDCG, but a second tool doing the same job earns less, so it rewards covering different jobs. |
| **Step coverage@10** | For each step of a request, is there a tool in the top 10 that fully does it? This is the "can the agent finish the task" metric. |
| **Redundancy@10** | How many relevant tools repeat a job already shown. |
| **p-value** | The chance the difference is just luck. Below 0.05 counts as real. 0.0001 is the smallest our test can report. |
| **Error bars** | Rough uncertainty. Bars that overlap can still be a real difference, because the test compares the same queries side by side. |
| **Kappa 0.79** | How much the two LLM judges agree beyond chance. 0.79 counts as strong agreement. They mostly disagree on 1 vs 0. |

## The 4 figures, most important first

**1. `main_metrics.png`: the headline.**
- The dark orange bar (`hybrid_rw_ex`, both upgrades) is the tallest on every metric.
- nDCG@10 rises from **0.489 to 0.664** (p = 0.0001), and it beats hybrid on 34 of 40 queries.
- Each upgrade alone also helps: rewriting 0.597, expansion 0.578.
- Two side points: dense beats BM25 (0.495 vs 0.381), but combining them (hybrid) adds nothing over dense.
- It's busy with 8 bars per group. On a slide, point at the dark orange vs the dark blue.

**2. `single_vs_multistep.png`: the agent story.**
- On the right panel, one-step queries are already easy (0.91 step coverage).
- On multi-step queries, plain hybrid covers only **0.59** of the steps, rewriting brings it to **0.73**, and both upgrades reach **0.85**.
- This backs the main argument: an agent needs every step covered, and splitting the request is what fixes that.

**3. `by_category.png`: where it helps.**
- Biggest gains: **filesystem 0.29 → 0.61** and **fetch 0.33 → 0.55**.
- Plain search fills those top 10s with Docker tools that share words like "config" or "port". The big Docker server holds 40% of all tools.
- Treat it as a hint: some categories have only 2–11 queries.

**4. `redundancy.png`: the surprise ("what didn't work").**
- Better systems show *more* duplicate tools, not fewer, because they find more relevant tools, including vendor copies.
- The duplicate-aware reranker barely changes anything (no significant gain). Text similarity can't tell a useful copy from an unrelated tool on the same server.
- This makes a good "challenges" slide, but it takes a sentence to explain.
