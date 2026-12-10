from typing import Any, Literal

from psycopg.rows import dict_row

from database.connection import get_connection

ProcessingStatus = Literal[
    "pending",
    "processing",
    "completed",
    "failed",
    "needs_review",
]


def create_lead(
    event_id: str,
    request_id: str,
    name: str,
    email: str,
    phone: str | None,
    message: str,
) -> tuple[dict[str, Any], bool]:
    """
    Create a lead or return the existing lead
    when the event has already been processed.

    Returns:
        (lead_record, created)

        created=True  -> New lead inserted.
        created=False -> Existing lead returned.
    """

    insert_query = """
        INSERT INTO leads (
            event_id,
            request_id,
            name,
            email,
            phone,
            message
        )
        VALUES (
            %s,
            %s::uuid,
            %s,
            %s,
            %s,
            %s
        )
        ON CONFLICT (event_id)
        DO NOTHING
        RETURNING
            id,
            event_id,
            request_id,
            name,
            email,
            phone,
            message,
            processing_status,
            external_crm_id,
            created_at;
    """

    select_query = """
        SELECT
            id,
            event_id,
            request_id,
            name,
            email,
            phone,
            message,
            processing_status,
            external_crm_id,
            created_at
        FROM leads
        WHERE event_id = %s;
    """

    parameters = (
        event_id,
        request_id,
        name,
        email,
        phone,
        message,
    )

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:

        cursor.execute(insert_query, parameters)

        result = cursor.fetchone()

        if result is not None:
            return result, True

        cursor.execute(select_query, (event_id,))

        result = cursor.fetchone()

    if result is None:
        raise RuntimeError(
            "Lead was not inserted or found."
        )

    return result, False


def get_lead_by_id(
    lead_id: int,
) -> dict[str, Any] | None:
    """
    Retrieve a lead from PostgreSQL using its ID.

    Returns the lead as a dictionary,
    or None if the lead does not exist.
    """

    query = """
        SELECT
            id,
            event_id,
            request_id,
            name,
            email,
            phone,
            message,
            processing_status,
            external_crm_id,
            created_at
        FROM leads
        WHERE id = %s;
    """

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:

        cursor.execute(query, (lead_id,))

        result = cursor.fetchone()

    return result


def get_lead_by_event_id(
    event_id: str,
) -> dict[str, Any] | None:
    """
    Retrieve a lead using its event ID.
    Return None if the event does not exist.
    """

    query = """
        SELECT
            id,
            event_id,
            request_id,
            name,
            email,
            phone,
            message,
            processing_status,
            external_crm_id,
            created_at
        FROM leads
        WHERE event_id = %s;
    """

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:

        cursor.execute(query, (event_id,))

        result = cursor.fetchone()

    return result


def update_processing_status(
    lead_id: int,
    status: ProcessingStatus,
) -> dict[str, Any] | None:
    """
    Update a lead's processing status.

    Return the updated lead record,
    or None if the lead does not exist.
    """

    query = """
        UPDATE leads
        SET processing_status = %s
        WHERE id = %s
        RETURNING
            id,
            event_id,
            request_id,
            name,
            email,
            phone,
            message,
            processing_status,
            external_crm_id,
            created_at;
    """

    with get_connection() as connection, connection.cursor(
        row_factory=dict_row
    ) as cursor:

        cursor.execute(
            query,
            (status, lead_id),
        )

        result = cursor.fetchone()

    return result
