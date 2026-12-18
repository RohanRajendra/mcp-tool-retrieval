# Relevance judging: Claude's extra instructions and output

Read `prompts/judge_rubric.md` first: it gives the task and the 0–3 scale. This file adds three
things only Claude does: equivalence groups, step numbers, and a scan for missed tools.

## 1. Equivalence groups

Follow `docs/equivalence_rule.md`. In short:

- A group is one job, named `verb-object` in lowercase with hyphens (`list-tables`, `move-file`).
- Every tool graded 2 or 3 gets at least one group. Tools graded 0 or 1 get none (`[]`).
- A tool that fully does several jobs gets every one of those groups.
- A grade-2 tool goes in the group of the job it partly does.
- Tools that can each do the same job by themselves share the group, whatever server they come from.
- Reuse a group name across queries when the job is the same.

## 2. Steps

The packet lists the request's steps, numbered from 1.

- For a **grade-3** tool, `steps` lists the step numbers the tool does fully by itself. It must not
  be empty. For a one-step request it is `[1]`.
- For grades 0, 1 and 2, `steps` is `[]`.

## 3. Missed tools

The packet's appendix lists every tool in the collection, one line each: `tool_id — first sentence
of its description`. Tools already in the pool are marked `[pooled]`.

After grading the pool, scan the whole appendix. If a tool that is **not** pooled would get grade 2
or 3, add it, with `source: "judge_added"`. Before adding it, look up its full description and
schema in `data/tools.jsonl` (match on `server_id` and `tool_name`), and grade it from those, not
from the one-line summary. Don't add tools that would get 0 or 1.

## 4. Output

Write one JSON object per line to `data/judgments/parts/<query_id>.jsonl`: one line for every
pooled tool (each exactly once), then one line for each tool you added. Fields:

| Field | Type | Value |
|---|---|---|
| `query_id` | str | the packet's query id, for example `"q07"` |
| `tool_id` | str | copied exactly from the packet: `server_id::tool_name` |
| `grade` | int | 0, 1, 2 or 3 |
| `groups` | list of str | non-empty if grade ≥ 2, otherwise `[]` |
| `steps` | list of int | 1-based step numbers the tool fully does; non-empty only if grade = 3, otherwise `[]` |
| `reason` | str | short, one sentence |
| `source` | str | `"pool"` for pooled tools, `"judge_added"` for tools you added |

Example line:

```json
{"query_id": "q01", "tool_id": "io.github.YawLabs/postgres-mcp::pg_query", "grade": 2, "groups": ["list-tables"], "steps": [], "reason": "Runs any SQL, so it lists tables only with a hand-written catalog query.", "source": "pool"}
```

Write nothing else to the file: no comments, no blank lines, no Markdown.
