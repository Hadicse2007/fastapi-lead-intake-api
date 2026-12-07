from typing import Any
from uuid import uuid4

import psycopg
import pytest

from database.lead_repository import (
    create_lead,
    get_lead_by_event_id,
    get_lead_by_id,
    update_processing_status,
)


def _create_sample_lead(
    event_id: str | None = None,
    name: str = "Test Lead",
) -> tuple[dict[str, Any], bool]:
    """Create a synthetic lead for repository tests."""

    return create_lead(
        event_id=event_id or f"evt_test_{uuid4().hex}",
        request_id=str(uuid4()),
        name=name,
        email=f"{uuid4().hex}@example.com",
        phone=None,
        message="Automated repository integration test.",
    )


def test_create_lead(clean_test_database):
    event_id = f"evt_create_{uuid4().hex}"

    lead, created = _create_sample_lead(
        event_id=event_id
    )

    assert created is True
    assert lead["event_id"] == event_id
    assert lead["name"] == "Test Lead"
    assert lead["processing_status"] == "pending"
    assert lead["external_crm_id"] is None


def test_get_lead_by_id(clean_test_database):
    created_lead, _ = _create_sample_lead()

    retrieved_lead = get_lead_by_id(
        created_lead["id"]
    )

    assert retrieved_lead is not None
    assert retrieved_lead["id"] == created_lead["id"]
    assert retrieved_lead["name"] == "Test Lead"


def test_get_lead_by_event_id(clean_test_database):
    event_id = f"evt_lookup_{uuid4().hex}"

    created_lead, _ = _create_sample_lead(
        event_id=event_id
    )

    retrieved_lead = get_lead_by_event_id(event_id)

    assert retrieved_lead is not None
    assert retrieved_lead["event_id"] == event_id
    assert retrieved_lead["id"] == created_lead["id"]


def test_duplicate_event_returns_existing_lead(
    clean_test_database,
):
    event_id = f"evt_duplicate_{uuid4().hex}"

    first_lead, first_created = _create_sample_lead(
        event_id=event_id,
        name="Original Lead",
    )

    second_lead, second_created = _create_sample_lead(
        event_id=event_id,
        name="Retry Payload",
    )

    assert first_created is True
    assert second_created is False
    assert first_lead["id"] == second_lead["id"]
    assert second_lead["name"] == "Original Lead"


def test_update_processing_status(clean_test_database):
    created_lead, _ = _create_sample_lead()

    updated_lead = update_processing_status(
        lead_id=created_lead["id"],
        status="completed",
    )

    assert updated_lead is not None
    assert updated_lead["processing_status"] == "completed"


def test_missing_lead_returns_none(clean_test_database):
    assert get_lead_by_id(999999) is None

    assert get_lead_by_event_id(
        "evt_does_not_exist"
    ) is None

    assert update_processing_status(
        lead_id=999999,
        status="completed",
    ) is None

def test_duplicate_request_id_rejected(clean_test_database):

    request_id = str(uuid4())

    first_event_id = f"evt_first_{uuid4().hex}"
    second_event_id = f"evt_second_{uuid4().hex}"

    create_lead(
        event_id=first_event_id,
        request_id=request_id,
        name="Original Lead",
        email="original@example.com",
        phone=None,
        message="Original request.",
    )

    with pytest.raises(psycopg.errors.UniqueViolation):

        create_lead(
            event_id=second_event_id,
            request_id=request_id,
            name="Duplicate Request",
            email="duplicate@example.com",
            phone=None,
            message="Duplicate request ID.",
        )

    original_lead = get_lead_by_event_id(first_event_id)

    assert original_lead is not None
    assert original_lead["name"] == "Original Lead"

    assert get_lead_by_event_id(second_event_id) is None

def test_invalid_processing_status_rejected(clean_test_database):

    lead, _ = _create_sample_lead()

    with pytest.raises(psycopg.errors.CheckViolation):

        update_processing_status(
            lead_id=lead["id"],
            status="archived",
        )

    unchanged_lead = get_lead_by_id(lead["id"])

    assert unchanged_lead is not None

    assert unchanged_lead["processing_status"] == "pending"