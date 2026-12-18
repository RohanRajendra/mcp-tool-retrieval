## Output

Return JSON only, one entry per tool: `tool_id`, `grade` (0–3), `reason` (at most 15 words).
Use each `tool_id` exactly as given. Grade every tool in the list exactly once.
The format is {"judgments": [{"tool_id": "...", "grade": 0, "reason": "..."}]}.
