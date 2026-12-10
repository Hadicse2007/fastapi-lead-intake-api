
from uuid import uuid4

import psycopg
import pytest

from database.event_repository import get_events_by_lead_id
from database.lead_repository import get_lead_by_event_id
from database.lead_service import create_lead_with_event


def test_create_lead_with_event_commits_both(
    clean_test_database,
):
    event_id = f"evt_{uuid4().hex}"

    lead, event = create_lead_with_event(
        event_id=event_id,
        request_id=str(uuid4()),
        name="Transaction Test Lead",
        email="transaction@example.com",
        phone=None,
        message="Testing atomic transaction.",
        event_type="lead.created",
        event_data={"source": "website"},
    )

    assert lead["id"] is not None
    assert event is not None

    assert event["lead_id"] == lead["id"]
    assert event["event_type"] == "lead.created"

    stored_events = get_events_by_lead_id(lead["id"])

    assert len(stored_events) == 1


def test_event_failure_rolls_back_lead(
    clean_test_database,
):
    event_id = f"evt_{uuid4().hex}"

    with pytest.raises(
        psycopg.errors.StringDataRightTruncation
    ):
        create_lead_with_event(
            event_id=event_id,
            request_id=str(uuid4()),
            name="Rollback Test Lead",
            email="rollback@example.com",
            phone=None,
            message="Testing transaction rollback.",
            event_type="x" * 51,
        )

    lead = get_lead_by_event_id(event_id)

    assert lead is None
