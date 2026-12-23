from types import SimpleNamespace as NS
from unittest.mock import patch

import pytest

from evaluate_leads import cases, score
from usage_tracking import capture_usage, record_usage


def sample():
    return NS(
        model="gpt-6-luna",
        usage=NS(
            input_tokens=1000,
            output_tokens=100,
            input_tokens_details=NS(cached_tokens=200, cache_write_tokens=100),
        ),
    )


def test_cost_and_isolation():
    with capture_usage() as outer:
        with capture_usage() as inner:
            record_usage(sample())
        assert not outer
        assert inner[0].estimated_usd == "0.000134500"
        record_usage(None)
        assert not outer


def test_cases():
    rows = cases("dev") + cases("eval")
    assert len({r["message"] for r in rows}) == 30
    assert len({r["id"] for r in rows}) == 30
    assert all(None not in r for r in rows)


@pytest.mark.parametrize("review", [False, True])
def test_scoring(review):
    c = cases("eval")[3]
    q = {
        "service_interest": c["service"],
        "urgency": c["urgency"],
        "needs_review": review,
        "reason": "=unsafe",
    }
    data = {
        "event_id": "e",
        "request_id": "r",
        "qualification": q,
        "needs_review": review,
        "status": "needs_review" if review else "classified",
    }
    r = score(c, "e", data)
    assert r["reason"] == "'=unsafe"
    assert r["critical"] is not review
    assert r["outcome"] == ("PASS" if review else "MISMATCH")
    assert score(c, "x", data)["outcome"] == "INVALID_RESPONSE"
    assert (
        score(
            c,
            "e",
            data
            | {"qualification": None, "needs_review": True, "status": "needs_review"},
        )["outcome"]
        == "FALLBACK"
    )


def test_endpoint_usage(monkeypatch):
    import os

    from fastapi.testclient import TestClient

    monkeypatch.setenv("API_KEY", os.getenv("API_KEY") or "offline")
    from main import APIkey, app

    response = sample()
    response.output_parsed = {
        "service_interest": "crm_integration",
        "urgency": "high",
        "reason": "CRM",
        "needs_review": False,
    }
    with patch("qualify_lead.get_openai_client") as client:
        client.return_value.responses.parse.return_value = response
        result = TestClient(app).post(
            "/leads/qualify",
            headers={"X-API-Key": APIkey},
            json={"event_id": "x", "message": "test"},
        )
    assert result.json()["usage"]["estimated_usd"] == "0.000134500"


@pytest.mark.parametrize("code,count", [(200, 10), (401, 1)])
def test_csv_run(monkeypatch, tmp_path, code, count):
    import csv
    import sys

    import evaluate_leads as runner

    def post(url, **kwargs):
        event = kwargs["json"]["event_id"]
        case = next(c for c in cases("dev") if event.endswith(c["id"]))
        review = case["review"] == "true"
        payload = {
            "event_id": event,
            "request_id": "request",
            "needs_review": review,
            "status": "needs_review" if review else "classified",
            "qualification": {
                "service_interest": case["service"],
                "urgency": case["urgency"],
                "needs_review": review,
                "reason": "test",
            },
            "usage": None,
        }
        return NS(status_code=code, json=lambda: payload)

    monkeypatch.setattr(sys, "argv", ["evaluate_leads.py", "dev", "--live"])
    monkeypatch.setattr(runner.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(runner, "getpass", lambda _: "fake-secret")
    monkeypatch.setattr(
        runner.requests,
        "get",
        lambda *a, **k: NS(status_code=200, json=lambda: {"status": "ok"}),
    )
    monkeypatch.setattr(runner.requests, "post", post)
    if code == 401:
        with pytest.raises(SystemExit, match="Incomplete"):
            runner.main()
    else:
        runner.main()
    path = next(tmp_path.rglob("*.csv"))
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == count
    assert all(r["outcome"] == ("PASS" if code == 200 else "HTTP_ERROR") for r in rows)
    assert "fake-secret" not in path.read_text()
