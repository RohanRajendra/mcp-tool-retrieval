"""Loading tools and queries, and building each tool's index text."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_tools(path: Path = ROOT / "data/tools.jsonl") -> list[dict]:
    tools = _read_jsonl(Path(path))
    seen: set[str] = set()
    for t in tools:
        tid = f"{t['server_id']}::{t['tool_name']}"
        assert tid not in seen, f"duplicate tool_id {tid}"
        seen.add(tid)
        t["tool_id"] = tid
    return tools


def load_queries(path: Path = ROOT / "data/queries.jsonl") -> list[dict]:
    return _read_jsonl(Path(path))


def split_name(name: str) -> str:
    """Split snake_case, kebab-case, dotted and camelCase names into lowercase words."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s)
    words = re.split(r"[^A-Za-z0-9]+", s)
    return " ".join(w.lower() for w in words if w)


def _schema(tool: dict) -> dict:
    for key in ("input_schema", "inputSchema", "parameters", "schema"):
        val = tool.get(key)
        if isinstance(val, dict):
            return val
    return {}


def _prop_lines(props: dict, prefix: str = "", depth: int = 0) -> list[str]:
    lines: list[str] = []
    if not isinstance(props, dict):
        return lines
    for name, spec in props.items():
        spec = spec if isinstance(spec, dict) else {}
        desc = spec.get("description") or ""
        lines.append(f"{prefix}{name}: {desc}".rstrip())
        if depth == 0:
            nested = spec.get("properties")
            if not nested and isinstance(spec.get("items"), dict):
                nested = spec["items"].get("properties")
            if isinstance(nested, dict):
                lines.extend(_prop_lines(nested, prefix=f"{prefix}{name}.", depth=1))
    return lines


def tool_text(tool: dict) -> str:
    name = tool["tool_name"]
    parts = [name, split_name(name)]
    if tool.get("title"):
        parts.append(str(tool["title"]))
    if tool.get("description"):
        parts.append(str(tool["description"]))
    parts.extend(_prop_lines(_schema(tool).get("properties") or {}))
    return "\n".join(p for p in parts if p)
