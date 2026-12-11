# Equivalence rule

We label tools that do the same job, so we can measure whether a ranking shows many different jobs
or the same job over and over (α-nDCG and the redundancy count).

## Groups

- A **group** is one job a tool does. Name it `verb-object`, in lowercase with hyphens. Examples:
  `list-tables`, `commit-history`, `move-file`, `fetch-page-text`.
- Groups are made per query. When the same job comes up in another query, reuse the same name.
- Tools from any server, or from the same server, that can each do the job **by themselves** share
  the group. Who made the tool and what it is called do not matter.

## Partial overlap

- A tool that does several jobs gets **every** group it fully does. Example: a tool that can both
  move and copy files gets `move-file` and `copy-file`.
- Only tools graded **2 or 3** get groups. Tools graded 0 or 1 get none.
- A **grade-3** tool goes in the group of each job it does by itself.
- A **grade-2** tool goes in the group of the job it partly does. Example: for "list the tables",
  a tool that runs any SQL query is grade 2 and goes in `list-tables`, because with a hand-written
  query it can do that job.

## Examples

| Query | Tool | Grade | Groups |
|---|---|---|---|
| List all tables in my local Postgres database | `list_tables` (Postgres, antonorlov) | 3 | `list-tables` |
| List all tables in my local Postgres database | `pg_list_tables` (Postgres, YawLabs) | 3 | `list-tables` |
| List all tables in my local Postgres database | `pg_query` (Postgres, YawLabs) | 2 | `list-tables` |
| Show me the commits made on this repo yesterday | `git_log` (Git reference) | 3 | `commit-history` |
| Show me the commits made on this repo yesterday | `list_commits` (GitHub) | 3 | `commit-history` |
