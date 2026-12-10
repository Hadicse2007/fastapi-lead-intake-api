
import os
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"

EXPECTED_TEST_DATABASE = "lead_intake_test_db"


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """
    Load and verify the dedicated test database.
    Create its schema if it does not exist.
    """

    load_dotenv(PROJECT_ROOT / ".env")

    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "TEST_DATABASE_URL is missing from .env"
        )

    if not SCHEMA_PATH.is_file():
        raise RuntimeError(
            f"Database schema file not found: {SCHEMA_PATH}"
        )

    schema_sql = SCHEMA_PATH.read_text(
        encoding="utf-8"
    )

    with psycopg.connect(
        database_url,
        connect_timeout=5,
    ) as connection:

        current_database = connection.execute(
            "SELECT current_database()"
        ).fetchone()[0]

        if current_database != EXPECTED_TEST_DATABASE:
            raise RuntimeError(
                "Unsafe database connection. "
                f"Expected {EXPECTED_TEST_DATABASE}, "
                f"received {current_database}."
            )

        connection.execute(schema_sql)

    return database_url


@pytest.fixture
def clean_test_database(
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: str,
) -> Iterator[None]:
    """
    Isolate repository tests using the test database.
    Clean records before and after each test.
    """

    monkeypatch.setenv(
        "DATABASE_URL",
        test_database_url,
    )

    def reset_database() -> None:

        with psycopg.connect(
            test_database_url,
            connect_timeout=5,
        ) as connection:

            current_database = connection.execute(
                "SELECT current_database()"
            ).fetchone()[0]

            if current_database != EXPECTED_TEST_DATABASE:
                raise RuntimeError(
                    "Refusing to clean a non-test database."
                )

            connection.execute(
                "TRUNCATE TABLE events, leads RESTART IDENTITY"
            )

    reset_database()

    yield

    reset_database()
