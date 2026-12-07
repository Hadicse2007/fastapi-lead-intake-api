
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables from the project root
load_dotenv(PROJECT_ROOT / ".env")


def get_connection() -> psycopg.Connection:
    """
    Create and return a PostgreSQL database connection.
    """

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. "
            "Check the project root .env file."
        )

    return psycopg.connect(
        database_url,
        connect_timeout=5
    )


def check_database_connection() -> tuple[str, str, str]:
    """
    Verify the database connection and return database details.
    """

    with get_connection() as connection:

        result = connection.execute(
            """
            SELECT
                current_database(),
                current_user,
                version();
            """
        ).fetchone()

    if result is None:
        raise RuntimeError("Database verification returned no result.")

    return result
