# Slide 4: Setup
**Time:** ~40 s

## Say this
To test this, I collected tools live from 14 real MCP servers and froze the list. I wrote 40 developer requests before reading any tool descriptions, so my wording couldn't copy theirs. I ran the requests through each system, and Claude graded the tools they found from 0 to 3. Gemini graded them again, and the two agreed well. I reviewed the grades and had the uneven ones fixed. Then I compared standard search methods with two upgrades that work the way an agent would. The first one, rewriting, breaks a request into one search per step.

## Key numbers
- 388 tools, 14 servers, 8 categories (data/FREEZE.md)
- 40 requests, 18 multi-step (2–4 steps), 22 single-step (data/queries.jsonl)
- 1,912 graded pairs = 1,802 pooled + 110 added by the judge (data/judgments/JUDGING.md)
- Grades: 125 at 3, 235 at 2, 333 at 1, 1,219 at 0 (data/judgments/JUDGING.md)
- Judge agreement, weighted kappa (linear): 0.792 on a 100-pair sample (25 per grade); 0.789 on all 1,802 pairs both judges graded (results/kappa_llm.md)
- Judges: Claude Opus 5.5 (`claude-opus-5-5`), Gemini 3.8 Flash (`gemini-3.8-flash`)

## Transition
Here's what those two upgrades actually produce.

## Background, in case someone asks
**What is an MCP server?**
MCP (Model Context Protocol) is a standard way to plug tools into an AI agent. An MCP server is a small program that gives the agent tools for one kind of job. Ours cover 8 jobs: files, Git, GitHub, Postgres databases, web browsers, fetching web pages, Docker containers, and library docs. For example, a filesystem server offers tools like "read a file" or "move a file".

**Who makes and hosts these servers?**
No one hosts them for us. They are open-source programs that their makers publish for anyone to download. The makers include GitHub (its official GitHub server), Microsoft (Playwright browser server), Google's Chrome DevTools team, the MCP project itself (reference filesystem, Git, and fetch servers), Upstash (Context7 docs lookup), and independent developers. Most were found through the official MCP Registry. We downloaded each one and ran it on our own machine in a throwaway Docker container, with default settings.

**How were they picked?**
Active, maintained in 2026, free to run, and the most-used option in its category. For several categories we picked two vendors on purpose, so the data has near-duplicate tools with different names.

**What did you ask each server?**
The standard MCP request `tools/list`, which means "what tools do you offer?" Each server replied with its tools: the tool's name, its description, and the inputs it takes. We saved those exactly as returned and pinned every version. The list was frozen on Dec 10, 2026, at 8:07 pm ET: 388 tools. The largest category is containers (164 tools) and the smallest is docs (2).

**What is a "graded pair," and where does 1,912 come from?**
A pair is one request plus one tool, for example "q01 + list_tables". Grading every tool for every request would be 40 × 388 = 15,520 pairs, too many. So, as in standard IR evaluation (pooling), we took each system's top 10 tools for each request (top 30 for the two systems the reranker reorders) and merged them. That gave 1,802 unique pairs. The judge also scanned the full tool list for each request and added 110 relevant tools that no system found. 1,802 + 110 = 1,912. The judge never saw which system found a tool, and the order was shuffled.

**What do the grades mean?**
- 3: does the request, or one required step of it, by itself
- 2: does it partly, only with extra steps, or looks up something a step needs (like the user's login)
- 1: related, but can't do the request
- 0: not relevant

**What did your review change?**
I found that "helper" tools were graded unevenly across GitHub requests: `git_remote` (finds the repo's owner and name) and `get_me` (finds the user's GitHub login). A targeted re-grade gave them grade 2 wherever a step needs that lookup. 26 rows changed, and no grade 3 was lowered (data/judgments/JUDGING.md, "Helper re-grade").

**What are the systems?**
- BM25: keyword search over each tool's name, description, and inputs.
- Dense: an off-the-shelf embedding model (`BAAI/bge-large-en-v1.5`) that matches by meaning.
- Hybrid: merges the BM25 and dense lists with reciprocal rank fusion (RRF, k = 60).
- Query rewriting: Gemini splits the request into one search per step.
- Tool expansion: Gemini writes 5 example requests for each tool, and we index those with the tool.
- Reranker: reorders the top 30 to push near-duplicate tools down (MMR).
