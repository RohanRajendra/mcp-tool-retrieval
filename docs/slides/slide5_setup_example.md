# Slide 5: Setup (example)
**Time:** ~20 s

## Say this
For example, "tag this commit and publish a release with notes from the merged PRs" became three searches: create the tag, fetch the merged PRs, create the release. Expansion has an LLM write example requests for each tool, so tools speak the user's language. Last, a reranker tries to push duplicates down.

## Key numbers
- q28 request (data/queries.jsonl) and its 3 step searches, verbatim (data/rewrites.jsonl)
- `move` tool, j0hanz filesystem server: 3 of its 5 example requests shown, verbatim (data/expansions.jsonl)
- Both written by Gemini 3.8 Flash (`gemini-3.8-flash`)

## Transition
So, did the agent-style upgrades help?

## If asked (optional)
- Q: Does the rewrite always match the real steps? A: Not always. For q28 it matched our 3 hand-written steps one to one. For q07, Gemini merged "create the folder" and "move the files" into one search.
- Q: Why do the `move` examples include copying? A: That tool really can copy files as well as move them, so it overlaps two jobs. Tools that only partly overlap made judging harder.
- Q: Did the AI see the test requests when writing tool examples? A: No. The tool expander only saw the tool's name, description, and inputs, and the rewriter only saw the request text.
