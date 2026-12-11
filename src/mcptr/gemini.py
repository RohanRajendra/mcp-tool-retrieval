"""The one gateway to Gemini. No other code imports the Gemini SDK.

Budget rules (see .agents/00_overview.md, "Gemini budget rules"):
- every call is checked against GEMINI_MAX_USD and GEMINI_MAX_REQUESTS first,
  using the worst case for that call (all of max_output_tokens used);
- every call is written to the ledger data/llm_raw/usage.jsonl with the API's
  own token counts and the cost in USD;
- every raw response is saved before parsing, and a saved batch is never
  requested again.
"""
from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

MODEL_ID = "gemini-3.8-flash"
# User-confirmed prices, valid through Dec 31, 2026. Output includes thinking.
PRICE_IN_PER_M = 0.75
PRICE_OUT_PER_M = 3.75
# Lowest thinking level gemini-3.8-flash accepts. Per the Gemini thinking docs
# (checked Dec 10, 2026): levels are low, medium, high; "minimal" is not
# supported on gemini-3.8-flash, and thinking cannot be turned off.
THINKING_LEVEL = "LOW"

RAW_DIR = ROOT / "data" / "llm_raw"
LEDGER = RAW_DIR / "usage.jsonl"

RETRY_SLEEPS = (10, 30, 60)
MAX_WORKERS = 4

_lock = threading.Lock()
_client_lock = threading.Lock()
_reserved_usd = 0.0
_reserved_requests = 0
_client = None


class GeminiStop(Exception):
    """Base class: the script should stop, keep what is saved, and report."""


class BudgetExceeded(GeminiStop):
    pass


class QuotaStop(GeminiStop):
    pass


class BadResponse(GeminiStop):
    """The response could not be parsed. Its raw text is kept as <batch>.bad.json."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def max_usd() -> float:
    return float(os.environ.get("GEMINI_MAX_USD", "3.00"))


def max_requests() -> int:
    return int(os.environ.get("GEMINI_MAX_REQUESTS", "150"))


def cost_usd(prompt_tokens: int, output_tokens: int) -> float:
    """output_tokens = candidates + thoughts."""
    return prompt_tokens * PRICE_IN_PER_M / 1e6 + output_tokens * PRICE_OUT_PER_M / 1e6


def estimate_input_tokens(prompt: str) -> int:
    return round(len(prompt) / 4)


def worst_case_usd(prompt: str, max_output_tokens: int) -> float:
    return len(prompt) / 4 * PRICE_IN_PER_M / 1e6 + max_output_tokens * PRICE_OUT_PER_M / 1e6


def _ledger_rows() -> list[dict]:
    if not LEDGER.exists():
        return []
    rows = []
    for line in LEDGER.read_text().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def spent_usd() -> float:
    return sum(r.get("cost_usd", 0.0) for r in _ledger_rows())


def request_count() -> int:
    return len(_ledger_rows())


def _append_ledger(row: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps(row) + "\n")


def _get_client():
    # One shared client, created once under a lock. (Creating several at once
    # let a discarded client close its connection under another thread.)
    global _client
    with _client_lock:
        if _client is None:
            from google import genai

            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                raise QuotaStop("GEMINI_API_KEY is not set in .env")
            _client = genai.Client(api_key=key)
        return _client


def _call_model(prompt: str, schema: dict, max_output_tokens: int) -> tuple[str, dict]:
    """One API call. Returns (response text, usage dict). Tests replace this."""
    from google.genai import types

    config = types.GenerateContentConfig(
        temperature=0,
        max_output_tokens=max_output_tokens,
        response_mime_type="application/json",
        response_json_schema=schema,
        thinking_config=types.ThinkingConfig(thinking_level=THINKING_LEVEL),
    )
    resp = _get_client().models.generate_content(model=MODEL_ID, contents=prompt, config=config)
    um = resp.usage_metadata
    finish = None
    if resp.candidates:
        fr = resp.candidates[0].finish_reason
        finish = getattr(fr, "value", fr)
    usage = {
        "prompt_token_count": (um.prompt_token_count or 0) if um else 0,
        "candidates_token_count": (um.candidates_token_count or 0) if um else 0,
        "thoughts_token_count": (um.thoughts_token_count or 0) if um else 0,
        "finish_reason": finish,
    }
    return resp.text or "", usage


def _classify_error(exc: Exception) -> str:
    """'retry' for 429/5xx rate or server errors; 'stop' for anything else."""
    code = getattr(exc, "code", None)
    text = f"{getattr(exc, 'status', '')} {getattr(exc, 'message', '')}".lower()
    if any(w in text for w in ("billing", "credit", "prepay", "permission", "api key")):
        return "stop"
    if code == 429 or (isinstance(code, int) and 500 <= code < 600):
        return "retry"
    return "stop"


def generate_json(job: str, batch_id: str, prompt: str, schema: dict, *,
                  max_output_tokens: int, dry_run: bool = False) -> dict:
    global _reserved_usd, _reserved_requests
    out_path = RAW_DIR / job / f"{batch_id}.json"
    bad_path = RAW_DIR / job / f"{batch_id}.bad.json"
    if out_path.exists():
        return json.loads(out_path.read_text())
    if bad_path.exists():
        raise BadResponse(f"{job}/{batch_id}: an earlier response did not parse; see {bad_path.name}")

    worst = worst_case_usd(prompt, max_output_tokens)
    if dry_run:
        print(f"[dry-run] {job}/{batch_id}: ~{estimate_input_tokens(prompt)} input tokens, "
              f"worst case ${worst:.4f}")
        return {}

    with _lock:
        spent = spent_usd()
        if spent + _reserved_usd + worst > max_usd():
            raise BudgetExceeded(
                f"{job}/{batch_id}: spent ${spent:.4f} + in flight ${_reserved_usd:.4f} "
                f"+ worst case ${worst:.4f} > cap ${max_usd():.2f}")
        if request_count() + _reserved_requests + 1 > max_requests():
            raise BudgetExceeded(f"{job}/{batch_id}: request cap {max_requests()} reached")
        _reserved_usd += worst
        _reserved_requests += 1

    try:
        attempt = 0
        while True:
            try:
                text, usage = _call_model(prompt, schema, max_output_tokens)
                status = "ok"
                break
            except Exception as exc:  # noqa: BLE001
                kind = _classify_error(exc)
                code = getattr(exc, "code", None)
                with _lock:
                    _append_ledger({
                        "job": job, "batch_id": batch_id, "time": now_iso(),
                        "status": f"error:{code}", "model": MODEL_ID,
                        "prompt_token_count": 0, "candidates_token_count": 0,
                        "thoughts_token_count": 0, "cost_usd": 0.0,
                    })
                if code is None and not hasattr(exc, "status"):
                    raise  # not an API error: a bug, let it surface
                msg = f"{job}/{batch_id}: {code} {getattr(exc, 'status', '')} {str(getattr(exc, 'message', ''))[:300]}"
                if kind == "retry" and attempt < len(RETRY_SLEEPS):
                    time.sleep(RETRY_SLEEPS[attempt])
                    attempt += 1
                    continue
                raise QuotaStop(msg) from None

        out_tokens = usage["candidates_token_count"] + usage["thoughts_token_count"]
        row = {
            "job": job, "batch_id": batch_id, "time": now_iso(), "status": status,
            "model": MODEL_ID,
            "prompt_token_count": usage["prompt_token_count"],
            "candidates_token_count": usage["candidates_token_count"],
            "thoughts_token_count": usage["thoughts_token_count"],
            "finish_reason": usage.get("finish_reason"),
            "cost_usd": round(cost_usd(usage["prompt_token_count"], out_tokens), 8),
        }
        with _lock:
            _append_ledger(row)
    finally:
        with _lock:
            _reserved_usd -= worst
            _reserved_requests -= 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        bad_path.write_text(text)
        raise BadResponse(
            f"{job}/{batch_id}: response did not parse (finish_reason={usage.get('finish_reason')}); "
            f"kept as {bad_path.name}") from None
    out_path.write_text(text)
    return parsed


class BatchResults(dict):
    """batch_id -> parsed dict, plus .errors (batch_id -> exception) and .stopped."""

    def __init__(self):
        super().__init__()
        self.errors: dict[str, Exception] = {}
        self.stopped: Exception | None = None


def run_batches(job: str, batches: list[tuple[str, str]], schema: dict, max_output_tokens: int,
                dry_run: bool = False, max_workers: int = MAX_WORKERS,
                est_output_tokens: int | None = None) -> BatchResults:
    results = BatchResults()
    if dry_run:
        todo = [(b, p) for b, p in batches if not (RAW_DIR / job / f"{b}.json").exists()]
        for b, p in todo:
            generate_json(job, b, p, schema, max_output_tokens=max_output_tokens, dry_run=True)
        in_tok = sum(len(p) / 4 for _, p in todo)
        worst = sum(worst_case_usd(p, max_output_tokens) for _, p in todo)
        print(f"[dry-run] {job}: {len(todo)} requests to make ({len(batches) - len(todo)} already saved)")
        print(f"[dry-run] ~{in_tok:,.0f} input tokens; worst case ${worst:.4f}")
        if est_output_tokens is not None:
            est = cost_usd(in_tok, est_output_tokens * len(todo))
            print(f"[dry-run] estimated ${est:.4f} (assuming ~{est_output_tokens} output tokens per request)")
        print(f"[dry-run] ledger so far: ${spent_usd():.4f} of ${max_usd():.2f}, "
              f"{request_count()} of {max_requests()} requests")
        return results

    stop = threading.Event()

    def work(batch_id: str, prompt: str):
        if stop.is_set():
            return batch_id, None, None
        try:
            return batch_id, generate_json(job, batch_id, prompt, schema,
                                           max_output_tokens=max_output_tokens), None
        except (BudgetExceeded, QuotaStop) as exc:
            stop.set()
            return batch_id, None, exc
        except BadResponse as exc:
            return batch_id, None, exc
        except Exception as exc:  # noqa: BLE001 - unexpected: stop, keep what is saved
            stop.set()
            return batch_id, None, QuotaStop(f"{job}/{batch_id}: unexpected {type(exc).__name__}: {exc}")

    with ThreadPoolExecutor(max_workers=min(max_workers, MAX_WORKERS)) as pool:
        futures = [pool.submit(work, b, p) for b, p in batches]
        for fut in futures:
            batch_id, parsed, exc = fut.result()
            if exc is not None:
                results.errors[batch_id] = exc
                if isinstance(exc, (BudgetExceeded, QuotaStop)) and results.stopped is None:
                    results.stopped = exc
            elif parsed is not None:
                results[batch_id] = parsed
    return results


def cost_report() -> str:
    rows = _ledger_rows()
    by_job: dict[str, float] = {}
    for r in rows:
        by_job[r["job"]] = by_job.get(r["job"], 0.0) + r.get("cost_usd", 0.0)
    parts = ", ".join(f"{j} ${c:.4f}" for j, c in sorted(by_job.items()))
    return (f"Gemini cost so far: ${spent_usd():.4f} of ${max_usd():.2f} cap "
            f"({request_count()} requests){'; ' + parts if parts else ''}")
