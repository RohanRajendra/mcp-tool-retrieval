# Error analysis

Grades are Claude's (0–3). "Group" is the job a grade-2/3 tool does. Tools are written `server::tool`, using the last part of the server ID. Numbers come from `results/per_query.csv`; rankings come from `scripts/compare_runs.py`. This is the v2 analysis, after the helper re-grade of `git_remote` and `get_me` (see `data/judgments/JUDGING.md`).

## Part 1. The duplicate-aware reranker (`rerank_hybrid` vs `hybrid`)

**Overall.** Cross-validation picked λ = 0.8 in 3 of 5 folds, λ = 0.5 in one (queries q07, q08, q19, q29, q30, q32, q38, q40) and λ = 0.4 in one (`results/rerank_cv.csv`), so the reranker mostly keeps hybrid's order. It changed the top 10 for 37 of 40 queries: 16 were reordered only, and 21 had 1–3 tools swapped in or out. nDCG@10 went up for 12 queries and down for 22. α-nDCG@10 went up for 9 and down for 17. Neither mean change is significant (`results/significance.md`).

**The pattern.** The reranker's similarity comes from embeddings of tool text, and tools from the same server read alike. So it mostly pushes down the second and third tools from a server already shown. That helps when the shown server is the wrong one (often the 154-tool Docker server), because a tool from a different server gets a slot. It hurts when the repeated tools are useful: a second tool that does the same job, or a helper for another step. The tool that takes their place is often irrelevant, from an unrelated server.

### Helped

**q14: "Change the port from 8080 to 9090 in my server config file."** nDCG 0.151 → 0.223, α-nDCG 0.000 → 0.103, step coverage 0 → 1.
Hybrid's top 10 is all Docker tools (`compose_port`, `system_reconnect`, `config_create`, …), matched on "port" and "config". The reranker pushed out two more Docker tools (`system_ping`, `system_login`, both grade 0). That let `filesystem-mcp::edit` (grade 3, "Replace exact, unique text snippets…") in at rank 10. It is the only tool in either top 10 that does the job.

**q37: "Download the standard Python .gitignore … and save it as .gitignore in my project."** nDCG 0.164 → 0.206, α-nDCG 0.000 → 0.128.
Hybrid has no grade-2/3 tool in its top 10. The reranker removed `github::create_repository` and `filesystem-mcp::search_text` (both 0). Two new tools came in: `git-mcp-server::git_clone` (grade 2, can clone the templates repo) and the unrelated `docker-mcp-server::compose_pause` (0). The gain comes from one grade-2 tool. Step coverage is still 0, because no grade-3 tool reached the top 10.

**q25: "What's eating up all the space in my downloads folder?"** nDCG 0.323 → 0.362, α-nDCG 0.492 → 0.578.
This was only a reorder. Hybrid ranked two Docker prune tools first (`image_prune`, `buildx_prune`, grade 0), matched on "space". `buildx_prune` was too similar to `image_prune`, so it moved down one place. That lifted `filesystem-mcp::list` (grade 3, lists files with sizes) from rank 3 to rank 2. Four grade-0 Docker tools are still in the top 10.

**q13: "What's inside the config folder of my project, including all its subfolders?"** nDCG 0.113 → 0.153.
Hybrid's top 10 holds nine Docker tools about compose or swarm "config". The reranker moved `filesystem-mcp::list` (grade 3, the only relevant tool) up from rank 6 to rank 5. It replaced `compose_images` (0) with `filesystem::search_files` (1). That is real diversity, but too little to fix a top 10 that is mostly wrong. `hybrid_rw_ex` fixes it (see Part 2).

**q08: "Create a new branch, commit my changes, and open a pull request."** nDCG 0.532 → 0.604, α-nDCG 0.395 → 0.551.
This query's fold used λ = 0.5. `github::update_pull_request_branch` (grade 0) was too similar to `create_pull_request` at rank 1, so it dropped from rank 2 to rank 3. That lifted `git::git_create_branch` (grade 2) to rank 2. At rank 10, `github::merge_pull_request` (0) was replaced by `github::create_or_update_file` (grade 2, groups commit-changes and push-branch), which covers two jobs not yet shown. Step coverage stays at 0.50: that tool is grade 2, and no grade-3 tool for staging and committing, or for pushing, is in either top 10.

### Hurt

**q28: "Tag the current commit as v2.1.0 and publish a GitHub release…"** nDCG 0.560 → 0.449, α-nDCG 0.395 → 0.328.
Redundancy fell from 2 to 1, but only because `github::get_latest_release` (grade 2, finds the last release) left the top 10. `git-mcp-server::git_tag` (grade 3, the only tool for step 1) dropped from rank 4 to rank 6. Two grade-0 tools came in: `docker-mcp-server::registry_tags` (Docker image tags, not git tags) and `git::git_commit`. Less redundancy here meant fewer useful tools, not more distinct ones. (The two `git_remote` tools, now grade 2, are in neither top 10.)

**q17: "What's different between my feature branch and main?"** nDCG 0.661 → 0.581, α-nDCG 0.582 → 0.538.
Two servers each have a `git_diff` that does the job (grade 3, same group). The reranker moved the second one, `git-mcp-server::git_diff`, from rank 2 to rank 4. The tools that moved up or came in are grade 0 or 1: `github::create_branch`, `git_rebase`, `docker::system_version`, `assign_copilot_to_issue`. α-nDCG gives the second `git_diff` half credit, which is still more than the grade-0 tools that took its place. Both `git_remote` tools (now grade 2) are missing from both top 10s; that lowers both scores from v1 but does not change the comparison.

**q34: "Run the SQL in migrations/004_add_status.sql against my local database."** nDCG 0.430 → 0.355, α-nDCG 0.378 → 0.303.
`postgres-mcp::pg_query` (grade 3, runs write SQL) is close in embedding space to `mcp-postgres-server::query`, which sits at rank 1. So it fell from rank 2 to rank 6. `docker-mcp-server::service_inspect` (grade 0) moved from rank 9 to rank 2, because it is unlike all the Postgres tools. The reranker cannot tell that the read-only `query` tool at rank 1 (grade 1) can't do the job and `pg_query` can.

**q33: "Add an index on orders.customer_id and check whether my lookup query got faster."** nDCG 0.507 → 0.448, α-nDCG 0.443 → 0.417.
Grade-0 tools from unrelated servers took ranks 2, 7 and 9: `context7::resolve-library-id` moved up from rank 5, and `github::sub_issue_write` and `chrome-devtools::fill_form` are new. Meanwhile `postgres-mcp::pg_explain` (grade 3, shows the query plan) fell from rank 7 to rank 8. The relevant tools here are all Postgres tools, so any push toward other servers costs relevance.

**q38: "Summarize this blog post for me in five bullets."** nDCG 0.168 → 0.086, α-nDCG 0.396 → 0.325, redundancy 2 → 0.
This query's fold used λ = 0.5. Three Chrome DevTools tools are grade 2 for "fetch the page text": `evaluate_script`, `navigate_page`, `take_snapshot`. The reranker kept only the first (moved from rank 5 to rank 3) and dropped the other two from the top 10. Their slots went to `docker-mcp-server::container_logs`, `chrome-devtools::performance_analyze_insight` and `chrome-devtools::lighthouse_audit`, all grade 0. Redundancy fell to 0 only because two useful tools left. The four grade-3 tools, the fetch servers' page-to-text tools (`fetch::fetch`, `fetch-mcp::fetch_reader`, …), are missing from both runs.

**q16: "What have I changed since my last commit?"** nDCG 0.575 → 0.534, α-nDCG 0.385 → 0.380.
`git::git_diff_staged` (grade 2) moved from rank 8 to rank 9. `filesystem-mcp::diff` (grade 1) left the top 10, and `docker-mcp-server::container_commit` (grade 0, "snapshot a container…") came in. `filesystem-mcp::undo` (grade 0) moved from rank 7 to rank 6. The Docker tool was picked because it differs from the git tools. It shares only the word "commit" with the query.

### What this means
The reranker has no way to tell a useful equivalent tool from a useless tool on the same server; both just look "similar". When the base ranking is mostly wrong (q13, q14, q25, q37), pushing down same-server tools makes room for a better one. When the base ranking is mostly right (q17, q28, q34), it swaps relevant tools for irrelevant ones. The same holds over `hybrid_rw_ex`: nDCG went up for 12 queries and down for 18, mean −0.007 (p = 0.029).

## Part 2. Query rewriting and tool expansion vs `hybrid`

**Overall.** `hybrid_rw` beats hybrid on nDCG@10 for 34 of 40 queries and loses on 3. `hybrid_rw_ex` wins on 34 and loses on 6. The biggest gains are on queries where hybrid's top 10 was taken over by one wrong server.

### Helped

**q39: "Keep clicking 'Load more' on this page until every comment is showing, then give me all the comments."** `hybrid_rw` nDCG 0.118 → 0.514.
Hybrid matched "comment" to GitHub's comment tools. Seven of its top 10 are grade-0 GitHub tools (`add_issue_comment`, `update_issue_comment`, …). The rewrites name the steps with browser words ("Click Load more button iteratively … using browser automation", "Extract all comments text from the page via browser automation"). They brought in `playwright::browser_click` (grade 3), `browser_find` and `browser_run_code_unsafe` (both grade 2), and moved `chrome-devtools::new_page` to rank 1.

**q19: "Find customers who placed more than five orders last month and save them to a CSV file."** `hybrid_rw` nDCG 0.025 → 0.362; `hybrid_rw_ex` 0.553.
The query never says "database" or "SQL". Hybrid returned Postgres admin stats, filesystem listing, and browser tracing tools, all grade 0 or 1. The rewrite "Query Postgres for customers with over five orders last month" names the system. All three SQL-runner tools (`mcp-postgres-server::query`, `postgres-mcp::pg_query`, `pg_readonly`, grade 3) came in. Step 2 (write the CSV) is still not covered (step coverage 0.50).

**q13: "What's inside the config folder of my project, including all its subfolders?"** `hybrid_rw_ex` nDCG 0.113 → 0.722, α-nDCG 0.233 → 0.969.
Hybrid's top 10 was nine grade-0 Docker "config" tools. With the rewrite ("List all files and subdirectories recursively inside the config folder") plus tool expansion, the top 3 are now `filesystem::list_directory` (2), `filesystem::directory_tree` (3) and `filesystem-mcp::list` (3). All nine Docker tools are gone; one other Docker tool, `container_archive_get` (0), is at rank 10.

### Hurt

**q24: "Restart the api container and show me its logs since the restart."** `hybrid_rw` nDCG 0.889 → 0.761.
Hybrid was already strong here (six repeats, all relevant). The rewrites pulled in `docker-mcp-server::container_run` (grade 0, creates a new container) and `system_info` (0). They pushed out `docker-mcp-server::container_restart` (grade 3, the restart tool on the largest server) and `compose_restart` (2). α-nDCG rose slightly (0.902 → 0.921), because the jobs that remain are more evenly covered. nDCG fell because two relevant tools were lost.

**q09: "List the open issues on this repo that I'm tagged in."** `hybrid_rw` nDCG 0.656 → 0.568.
The top two (`list_issues` 2, `search_issues` 3) did not change. Below them, `list_issue_types` and `list_issue_fields` (grade 1) were replaced by GitHub pull-request, commit, and tag tools (`search_commits`, `list_pull_requests`, `pull_request_read`, `get_tag`), all grade 0. The single rewrite ("Fetch open GitHub issues where current user is mentioned") adds no new step for a 1-step query. Its extra ranked lists mostly add noise from nearby GitHub tools.
