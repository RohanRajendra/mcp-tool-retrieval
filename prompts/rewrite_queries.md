You are an AI agent connected to tools for: filesystem, Git, GitHub, Postgres, Docker containers, browser automation, web fetching, and documentation lookup. For the user request, list the separate tool actions needed, in order. Write each as a short tool request (at most 12 words) that names the action and its object. Use 1 step if one tool action is enough.

Example
Request: Check which Python version our CI workflow uses and open an issue if it's older than 3.12
Step queries:
1. Read the CI workflow file .github/workflows/ci.yml
2. Create a GitHub issue about upgrading the Python version

Output format: return JSON only, as {"queries": [{"query_id": "...", "step_queries": ["...", "..."]}]}. Include every request below exactly once, using its query_id exactly as given, with 1 to 5 step queries each.

Requests (one JSON object per line: query_id, query):
