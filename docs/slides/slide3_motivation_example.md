# Slide 3: Motivation (example)
**Time:** ~15 s

## Say this
Here's a concrete case: moving a file is called `move_file` on one server and just `move` on another. Both are correct, so a good system should find both. But showing both still uses up the agent's limited context.

## Key numbers
- `move_file`, reference filesystem server (modelcontextprotocol/servers, v2.3.0), inputs `source`, `destination` (data/tools.jsonl)
- `move`, j0hanz filesystem server (v2.20.0), inputs `moves`, `copy`, `overwrite` (data/tools.jsonl)
- Descriptions on the slide are the first sentences, copied as the servers return them and cut at "…" (data/tools.jsonl)
- Listed as a cross-vendor duplicate in data/SELECTION.md, "Examples of cross-vendor duplicates"

## Transition
To test those guesses, I built a test set from real servers.

## If asked (optional)
- Q: Are they really the same? A: Mostly. Both move and rename files. j0hanz's `move` can also copy (`copy: true`), so it overlaps two reference tools, `move_file` and `copy_file`. The judging rule gives a tool every job it fully does (docs/equivalence_rule.md).
- Q: Other examples? A: `get_file_info` vs `stat` (file size and dates), `list_directory` vs `list` (list a folder), and `git_log` on both the reference and cyanheads Git servers (data/SELECTION.md).
- Q: Why does context matter? A: The agent reads every tool it is shown (name, description, inputs). Long lists cost tokens and make picking the right tool harder; RAG-MCP (arXiv 2505.03275) studies this.
