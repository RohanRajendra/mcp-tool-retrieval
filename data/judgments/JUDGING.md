# Claude relevance judgments

## How they were made

- **Judge:** Claude Opus 5.5 (`claude-opus-5-5`), run as 8 Claude Code subagents in parallel, 5 queries each.
- **Date:** 2026-12-10 (US Eastern).
- **Prompts:** `prompts/judge_rubric.md` (task and 0–3 scale; the same text the Gemini judge gets) and
  `prompts/judge_output_claude.md` (equivalence groups, step numbers, missed-tools scan, output format).
  Groups follow `docs/equivalence_rule.md`.
- **Input:** one packet per query, `data/judging/packets/<query_id>.md`, built by
  `scripts/make_judging_packets.py`. The pooled tools appear in a shuffled order (seed 13), with no ranks, scores or
  system names. An appendix lists every tool in the collection for the missed-tools scan.
- Judges were told not to open the pool file, the run files, or the old sample judgments. q01–q12 were graded fresh.
- **Merge and checks:** `scripts/merge_judgments.py` built `claude.jsonl` from `parts/` and passed every check:
  every pooled pair graded exactly once, valid grades, groups and steps, and every `tool_id` in `tools.jsonl`.

## Counts

These are the counts after the helper re-grade (see the end of this file). The first version had 1,902
pairs: 100 judge-added, and 125 / 224 / 333 / 1,220 at grades 3 / 2 / 1 / 0.

| | Pairs |
|---|---|
| Pooled pairs | 1,802 |
| Judge-added (not in the pool) | 110 (92 at grade 2, 18 at grade 3) |
| **Total** | **1,912** |

| Grade | Pairs |
|---|---|
| 3 | 125 |
| 2 | 235 |
| 1 | 333 |
| 0 | 1,219 |

- Distinct equivalence groups: 66.
- Every query has at least one grade-3 tool.
- **Steps with no grade-3 tool:** q28 step 3, "create a GitHub release for the tag with those notes". No tool in
  the collection creates a release. This is a collection gap. `http_post` got grade 2, because it could call
  GitHub's API by hand.

## Things to know

1. **Out-of-date narratives in q03 and q04.** These two narratives were written before the collection freeze.
   They say there is no secret-scanning tool (q03) and no docs tool (q04). Both were added at the freeze (see
   `data/FREEZE.md`). The judges graded from the tools: GitHub `list_secret_scanning_alerts` got 3 on q03 (its
   description doesn't say whether it covers past commits), and Context7 `query-docs` got 3 on q04
   (`resolve-library-id` got 2). The narratives are in `data/queries.jsonl` and have not been changed.
2. **Helper tools (`git_remote`, `get_me`) were graded unevenly in the first version.** This is fixed by the
   helper re-grade at the end of this file.
3. **Judgment calls the judges flagged** (all from tool descriptions, as the rubric says):
   - q09: `search_issues` is the only grade 3. Its description doesn't say whether filters like `mentions:` work.
   - q10: `browser_run_code_unsafe` got 2, not 3, the same way general SQL tools get 2.
   - q13: name-search tools (`search_files`, `find_files`) got 1, following the narrative, though a `**` glob could list everything.
   - q14: `patch` was added at 3, because it edits the file in place.
   - q16: only cyanheads `git_diff` got 3. The reference `git_diff` describes only branch or commit diffs, so it got 2.
   - q19: the pool had no tool that writes a file. The judges added `write_file`, `create` and `append_file` at 3 for step 2.
   - q20: generic `http_get` got 2 and the HTML-to-text fetch tools got 1. The judge was unsure about this split.
   - q22: all 13 judge-added tools were missed by every system: 4 fetch tools at 3 (the narrative says fetching the README URL works) and 9 browser tools at 2.
   - q30: `get_secret_scanning_alert` got 3 for step 2, but its description doesn't say it returns the file and commit.
   - q33/q34: antonorlov `execute` got 2, because its description says writes are "Currently DISABLED". `pg_query` got 3.
   - q36: L337 `container_list` got 3, because with `verbose=True` it returns the full inspect data.
   - q37: `git_clone` got 2, although the narrative calls local Git tools irrelevant. It does download the templates repo.
4. **Run problem, no effect on the data:** the judge subagents shared one scratch folder, and one overwrote
   another's helper script during the run. That judge moved to its own folder. Every part file passed the checks.

## Helper re-grade (2026-12-10)

The first version graded helper lookups unevenly across GitHub queries. A targeted re-grade, approved by the user,
fixed them. No other judgments changed.

**Rule:** grade 2 when a GitHub step needs this lookup for the user's current repo or login. This follows the
scale's grade 2, "looks up something a step needs (such as the user's login)". It is applied by meaning, not by
exact words.

- Every `git_remote` tool (Git reference and cyanheads) gets grade 2 and group `find-repo-remote` on queries that
  refer to the user's current repo and have a GitHub step that needs its owner/name: q02, q03, q08, q09, q10, q12,
  q17, q20, q28, q29, q30.
- GitHub `get_me` gets grade 2 and group `get-user-login` where a GitHub step needs the user's login: q09, q12, q26.
- Re-graded tools have empty `steps`. A tool that was not in a query's pool was added with `source: "judge_added"`.
  No grade 3 was lowered.

**Changes (26 rows):**

| Change | Rows | Where |
|---|---|---|
| Added at grade 2 (judge-added) | 11 | `git_remote` ×2 on q02, q12, q17, q20, q28; cyanheads `git_remote` on q03 |
| Raised 0 → 2 | 1 | Git reference `git_remote` on q03 |
| Group renamed only (grade stays 2) | 13 | `git_remote` ×2 on q08, q09, q10, q29, q30; `get_me` on q09, q12, q26 |
| Removed | 1 | `get_me` on q08: opening a pull request doesn't need the login, so it is now grade 1. It was a judge-added row, and judges add only tools that earn 2 or 3, so the row was removed (unjudged counts as 0). |

The re-grade was applied to `data/judgments/parts/` and merged with `scripts/merge_judgments.py`, and every check
passed. Results computed before this re-grade (the `results_ready` run) used the first version.
