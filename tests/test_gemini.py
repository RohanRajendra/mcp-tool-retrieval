"""Tests for the Gemini gateway. No network: _call_model is replaced."""
import json
import threading
import time

import pytest

from mcptr import gemini

SCHEMA = {"type": "object"}


@pytest.fixture
def gw(tmp_path, monkeypatch):
    monkeypatch.setattr(gemini, "RAW_DIR", tmp_path / "llm_raw")
    monkeypatch.setattr(gemini, "LEDGER", tmp_path / "llm_raw" / "usage.jsonl")
    monkeypatch.setenv("GEMINI_MAX_USD", "3.00")
    monkeypatch.setenv("GEMINI_MAX_REQUESTS", "150")
    calls = []

    def fake_call(prompt, schema, max_output_tokens):
        calls.append(prompt)
        return json.dumps({"ok": True}), {
            "prompt_token_count": 1000, "candidates_token_count": 200,
            "thoughts_token_count": 100, "finish_reason": "STOP"}

    monkeypatch.setattr(gemini, "_call_model", fake_call)

    def no_client():
        raise AssertionError("real client must not be created in tests")

    monkeypatch.setattr(gemini, "_get_client", no_client)
    return calls


def test_cached_batch_makes_no_call(gw):
    path = gemini.RAW_DIR / "job" / "b01.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"cached": 1}))
    out = gemini.generate_json("job", "b01", "prompt", SCHEMA, max_output_tokens=100)
    assert out == {"cached": 1}
    assert gw == []


def test_budget_usd_exceeded_raises(gw, monkeypatch):
    # worst case for this call: 8000 out tokens * 3.75e-6 = $0.03 > $0.01 cap
    monkeypatch.setenv("GEMINI_MAX_USD", "0.01")
    with pytest.raises(gemini.BudgetExceeded):
        gemini.generate_json("job", "b01", "prompt", SCHEMA, max_output_tokens=8000)
    assert gw == []


def test_request_cap_raises(gw, monkeypatch):
    monkeypatch.setenv("GEMINI_MAX_REQUESTS", "1")
    gemini.generate_json("job", "b01", "p1", SCHEMA, max_output_tokens=100)
    with pytest.raises(gemini.BudgetExceeded):
        gemini.generate_json("job", "b02", "p2", SCHEMA, max_output_tokens=100)
    assert len(gw) == 1


def test_dry_run_makes_no_call(gw):
    out = gemini.generate_json("job", "b01", "prompt", SCHEMA, max_output_tokens=100, dry_run=True)
    assert out == {}
    assert gw == []
    assert not gemini.LEDGER.exists()
    res = gemini.run_batches("job", [("b01", "x"), ("b02", "y")], SCHEMA, 100, dry_run=True)
    assert dict(res) == {}
    assert gw == []


def test_ledger_records_cost_from_usage(gw):
    gemini.generate_json("job", "b01", "prompt", SCHEMA, max_output_tokens=100)
    rows = [json.loads(line) for line in gemini.LEDGER.read_text().splitlines()]
    assert len(rows) == 1
    row = rows[0]
    assert row["prompt_token_count"] == 1000
    assert row["candidates_token_count"] == 200
    assert row["thoughts_token_count"] == 100
    assert row["cost_usd"] == pytest.approx(1000 * 0.75e-6 + 300 * 3.75e-6)
    assert gemini.spent_usd() == pytest.approx(1000 * 0.75e-6 + 300 * 3.75e-6)
    assert gemini.request_count() == 1
    # raw response saved
    assert json.loads((gemini.RAW_DIR / "job" / "b01.json").read_text()) == {"ok": True}


def test_concurrent_calls_respect_cap(gw, monkeypatch):
    # Each call's worst case: 1000 out tokens * 3.75e-6 = $0.00375 (prompt is tiny).
    # Cap $0.0115 allows 3 in flight; each actual call is billed at its worst case,
    # so no fourth call fits later either.
    monkeypatch.setenv("GEMINI_MAX_USD", "0.0115")
    lock = threading.Lock()
    made = []

    def slow_call(prompt, schema, max_output_tokens):
        time.sleep(0.05)
        with lock:
            made.append(prompt)
        return "{}", {"prompt_token_count": 0, "candidates_token_count": 1000,
                      "thoughts_token_count": 0, "finish_reason": "STOP"}

    monkeypatch.setattr(gemini, "_call_model", slow_call)
    errors = []

    def go(i):
        try:
            gemini.generate_json("job", f"b{i:02d}", "p", SCHEMA, max_output_tokens=1000)
        except gemini.BudgetExceeded as exc:
            errors.append(exc)

    threads = [threading.Thread(target=go, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(made) == 3
    assert len(errors) == 7


def test_retry_then_quota_stop(gw, monkeypatch):
    monkeypatch.setattr(gemini, "RETRY_SLEEPS", (0, 0, 0))

    class FakeAPIError(Exception):
        def __init__(self, code, status, message):
            self.code, self.status, self.message = code, status, message

    attempts = []

    def failing(prompt, schema, max_output_tokens):
        attempts.append(1)
        raise FakeAPIError(503, "UNAVAILABLE", "overloaded")

    monkeypatch.setattr(gemini, "_call_model", failing)
    with pytest.raises(gemini.QuotaStop):
        gemini.generate_json("job", "b01", "p", SCHEMA, max_output_tokens=100)
    assert len(attempts) == 4  # first try + 3 retries

    attempts.clear()

    def billing(prompt, schema, max_output_tokens):
        attempts.append(1)
        raise FakeAPIError(429, "RESOURCE_EXHAUSTED", "check your plan and billing details")

    monkeypatch.setattr(gemini, "_call_model", billing)
    with pytest.raises(gemini.QuotaStop):
        gemini.generate_json("job", "b02", "p", SCHEMA, max_output_tokens=100)
    assert len(attempts) == 1  # billing errors are not retried


def test_bad_json_kept_and_not_requested_again(gw, monkeypatch):
    monkeypatch.setattr(gemini, "_call_model", lambda p, s, m: ("{not json", {
        "prompt_token_count": 1, "candidates_token_count": 1,
        "thoughts_token_count": 0, "finish_reason": "MAX_TOKENS"}))
    with pytest.raises(gemini.BadResponse):
        gemini.generate_json("job", "b01", "p", SCHEMA, max_output_tokens=100)
    assert (gemini.RAW_DIR / "job" / "b01.bad.json").read_text() == "{not json"
    with pytest.raises(gemini.BadResponse):
        gemini.generate_json("job", "b01", "p", SCHEMA, max_output_tokens=100)
    assert gemini.request_count() == 1


def test_run_batches_stops_on_budget(gw, monkeypatch):
    monkeypatch.setenv("GEMINI_MAX_REQUESTS", "2")
    res = gemini.run_batches("job", [(f"b{i}", f"p{i}") for i in range(6)], SCHEMA, 100,
                             max_workers=1)
    assert len(res) == 2
    assert isinstance(res.stopped, gemini.BudgetExceeded)
    assert len(gw) == 2


def test_run_batches_stops_on_unexpected_error(gw, monkeypatch):
    def boom(prompt, schema, max_output_tokens):
        raise RuntimeError("client closed")

    monkeypatch.setattr(gemini, "_call_model", boom)
    res = gemini.run_batches("job", [("b1", "p1"), ("b2", "p2")], SCHEMA, 100, max_workers=1)
    assert len(res) == 0
    assert isinstance(res.stopped, gemini.QuotaStop)
