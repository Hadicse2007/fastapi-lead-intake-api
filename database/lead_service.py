
from typing import Any

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from database.connection import get_connection


def create_lead_with_event(
    event_id: str,
    request_id: str,
    name: str,
    email: str,
    phone: str | None,
    message: str,
    event_type: str = "lead.created",
    event_data: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """
    Create a lead and its event in one transaction.

    If event_id already exists, return the existing lead
    without creating another event.
    """

    payload = Jsonb(event_data) if event_data is not None else None

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:

        # Step 1: Create the lead
        cursor.execute(
            """
            INSERT INTO leads (
                event_id,
                request_id,
                name,
                email,
                phone,
                message
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (event_id) DO NOTHING
            RETURNING
                id,
                event_id,
                request_id,
                name,
                email,
                phone,
                message,
                processing_status,
                created_at
            """,
            (
                event_id,
                request_id,
                name,
                email,
                phone,
                message,
            ),
        )

        lead = cursor.fetchone()

        # Step 2: Handle duplicate event ID
        if lead is None:
            cursor.execute(
                """
                SELECT
                    id,
                    event_id,
                    request_id,
                    name,
                    email,
                    phone,
                    message,
                    processing_status,
                    created_at
                FROM leads
                WHERE event_id = %s
                """,
                (event_id,),
            )

            lead = cursor.fetchone()

            if lead is None:
                raise RuntimeError(
                    "Lead creation failed."
                )

            return lead, None

        # Step 3: Create the associated event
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
            (
                lead["id"],
                event_type,
                payload,
            ),
        )

        event = cursor.fetchone()

        if event is None:
            raise RuntimeError(
                "Event creation failed."
            )

        # Successful exit commits both operations.
        return lead, event
