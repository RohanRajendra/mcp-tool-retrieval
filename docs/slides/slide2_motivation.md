# Slide 2: Motivation
**Time:** ~30 s

## Say this
Before this course, I worked on a multi-agent orchestration system. Each agent could reach many tool servers, so for every user request it first had to pick a few tools. We used the retrieval methods we knew, and they picked tools poorly. An outside framework we plugged in did much better. This project is my attempt to understand why. The cards are my guesses at the reasons.

## Key numbers
- 388 tools from 14 MCP servers (data/FREEZE.md; checked against data/tools.jsonl)
- ToolRet, arXiv 2503.01763: strong IR models perform poorly on tool retrieval (docs/pitch.md; brief §1)

## Transition
Here's a concrete case.

## If asked (optional)
- Q: What is MCP? A: The Model Context Protocol, a standard way for an AI agent to connect to outside servers that offer tools. The agent reads each tool's name, description, and input schema, then picks which one to call.
- Q: Why not just load every tool into the prompt? A: It costs context and hurts tool choice. RAG-MCP (arXiv 2505.03275) studies this prompt bloat.
