
from uuid import uuid4

import psycopg
import pytest

from database.event_repository import (
    create_event,
    get_event_by_id,
    get_events_by_lead_id,
)
from database.lead_repository import create_lead


def _create_test_lead():
    lead, _ = create_lead(
        event_id=f"evt_{uuid4().hex}",
        request_id=str(uuid4()),
        name="Test Lead",
        email="test@example.com",
        phone=None,
        message="Testing event repository.",
    )

    return lead


def test_create_event(clean_test_database):
    lead = _create_test_lead()

    event = create_event(
        lead_id=lead["id"],
        event_type="lead.created",
        event_data={"source": "website"},
    )

    assert event["id"] is not None
    assert event["lead_id"] == lead["id"]
    assert event["event_type"] == "lead.created"
    assert event["event_data"] == {"source": "website"}


def test_get_event_by_id(clean_test_database):
    lead = _create_test_lead()

    created_event = create_event(
        lead_id=lead["id"],
        event_type="qualification.completed",
    )

    event = get_event_by_id(created_event["id"])

    assert event is not None
    assert event["id"] == created_event["id"]
    assert event["event_type"] == "qualification.completed"


def test_get_events_by_lead_id(clean_test_database):
    lead = _create_test_lead()

    create_event(
        lead_id=lead["id"],
        event_type="lead.created",
    )

    create_event(
        lead_id=lead["id"],
        event_type="qualification.completed",
    )

    events = get_events_by_lead_id(lead["id"])

    assert len(events) == 2

    assert [
        event["event_type"] for event in events
    ] == [
        "lead.created",
        "qualification.completed",
    ]


def test_invalid_lead_id_rejected(clean_test_database):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        create_event(
            lead_id=999999,
            event_type="lead.created",
        )


def test_missing_event_returns_none(clean_test_database):
    assert get_event_by_id(999999) is None


def test_lead_without_events_returns_empty_list(clean_test_database):
    lead = _create_test_lead()

    assert get_events_by_lead_id(lead["id"]) == []
