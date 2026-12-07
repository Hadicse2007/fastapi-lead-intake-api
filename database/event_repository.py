
from typing import Any

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from database.connection import get_connection


def create_event(
    lead_id: int,
    event_type: str,
    event_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create an event associated with a lead."""

    payload = Jsonb(event_data) if event_data is not None else None

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:
        cursor.execute(
            """
            INSERT INTO events (
                lead_id,
                event_type,
                event_data
            )
            VALUES (%s, %s, %s)
            RETURNING
                id,
                lead_id,
                event_type,
                event_data,
                created_at
            """,
            (lead_id, event_type, payload),
        )

        event = cursor.fetchone()

        if event is None:
            raise RuntimeError("Event creation failed.")

        return event


def get_event_by_id(event_id: int) -> dict[str, Any] | None:
    """Retrieve an event using its ID."""

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:
        cursor.execute(
            """
            SELECT
                id,
                lead_id,
                event_type,
                event_data,
                created_at
            FROM events
            WHERE id = %s
            """,
            (event_id,),
        )

        return cursor.fetchone()


def get_events_by_lead_id(
    lead_id: int,
) -> list[dict[str, Any]]:
    """Retrieve all events associated with a lead."""

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:
        cursor.execute(
            """
            SELECT
                id,
                lead_id,
                event_type,
                event_data,
                created_at
            FROM events
            WHERE lead_id = %s
            ORDER BY created_at ASC, id ASC
            """,
            (lead_id,),
        )

        return cursor.fetchall()
