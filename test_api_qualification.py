import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("API_KEY", "offline-test-key")

from main import APIkey, app

client = TestClient(app)
url = "/leads/qualify"
headers = {"X-API-Key": APIkey}
lead = {"event_id": "eval-001", "message": " CRM integration please "}
result = {
    "service_interest": "crm_integration",
    "urgency": "medium",
    "reason": "Explicit request for CRM",
    "needs_review": False,
}


@pytest.mark.parametrize("auth", [{}, {"X-API-Key": APIkey + "-invalid"}])
def test_auth_before_model(auth):
    with patch("main.qualify_lead") as model:
        assert client.post(url, json=lead, headers=auth).status_code == 401
        model.assert_not_called()


@pytest.mark.parametrize(
    "bad",
    [
        {"message": "  "},
        {"message": "x" * 4001},
        {"event_id": ""},
        {"email": "unneeded@example.com"},
    ],
)
def test_validation_before_model(bad):
    with patch("main.qualify_lead") as model:
        assert client.post(url, json=lead | bad, headers=headers).status_code == 422
        model.assert_not_called()


@pytest.mark.parametrize(
    "changes,review",
    [
        ({}, False),
        ({"needs_review": True}, True),
        ({"service_interest": "other"}, True),
    ],
)
def test_review_routing(changes, review):
    with patch("main.qualify_lead", return_value=result | changes) as model:
        data = client.post(url, json=lead, headers=headers).json()
        model.assert_called_once_with(lead["message"].strip())
    assert data["event_id"] == lead["event_id"]
    assert data["status"] == ("needs_review" if review else "classified")
    assert data["needs_review"] is data["qualification"]["needs_review"] is review


@pytest.mark.parametrize(
    "output",
    [
        RuntimeError("internal detail"),
        TimeoutError(),
        None,
        {"urgency": "unknown"},
        result | {"reason": " "},
    ],
)
def test_fallback(output):
    with patch("main.qualify_lead", side_effect=[output]):
        response = client.post(url, json=lead, headers=headers)
    assert response.status_code == 200
    assert "internal detail" not in response.text
    assert response.json()["needs_review"] is True
    assert response.json()["qualification"] is None
