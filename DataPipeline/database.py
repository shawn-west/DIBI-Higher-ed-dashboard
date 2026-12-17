"""Manage PostgreSQL connections and researcher persistence."""

import os
import psycopg
from psycopg import sql
from pathlib import Path
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parent / ".env")


def get_connection() -> psycopg.Connection:
    """Establish a PostgreSQL connection using environment variables.

    Returns:
        An active PostgreSQL connection.

    Raises:
        psycopg.OperationalError: If the database connection fails.
    """
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=10
    )

def upsert_university(
    conn: psycopg.Connection,
    university: dict
) -> int:
    """Insert or update a university while preserving known information.

    Args:
        conn: An active PostgreSQL connection.
        university: A standardized university dictionary.

    Returns:
        The permanent university ID.

    Raises:
        psycopg.Error: If the database operation fails.
    """
    query = """
        INSERT INTO universities (
            university_name,
            university_type,
            university_link
        )
        VALUES (%s, %s, %s)

        ON CONFLICT (university_name)
        DO UPDATE SET
            university_type = COALESCE(
                EXCLUDED.university_type,
                universities.university_type
            ),
            university_link = COALESCE(
                EXCLUDED.university_link,
                universities.university_link
            )

        RETURNING university_id;
    """

    with conn.cursor() as cursor:
        cursor.execute(query, (
            university["name"],
            university.get("type"),
            university.get("link")
        ))

        return cursor.fetchone()[0]


RESEARCHER_FIELDS = (
    "university_id",
    "name",
    "title",
    "email",
    "phone_number",
    "city",
    "state",
    "country",
    "key_terms",
    "self_identified_expertise",
    "bio_link",
    "bio",
    "related_sites",
    "may_9th"
)

def upsert_researcher(
    conn: psycopg.Connection,
    researcher: dict,
    university_id: int
) -> int:
    """Insert or partially update a researcher.

    Args:
        conn: An active PostgreSQL connection.
        researcher: A standardized researcher dictionary.
        university_id: The associated university ID.

    Returns:
        The permanent researcher ID.
    """
    researcher_id = researcher["researcher_id"]

    data = {
        **researcher,
        "university_id": university_id
    }

    fields = {
        field: data[field]
        for field in RESEARCHER_FIELDS
        if field in data
    }

    insert_fields = ["researcher_id", *fields.keys()]
    values = [researcher_id, *fields.values()]

    assignments = [
        sql.SQL("{} = EXCLUDED.{}").format(
            sql.Identifier(field),
            sql.Identifier(field)
        )
        for field in fields
    ]

    assignments.append(
        sql.SQL("updated_at = CURRENT_TIMESTAMP")
    )

    query = sql.SQL("""
        INSERT INTO researchers ({columns})
        VALUES ({placeholders})

        ON CONFLICT (researcher_id)
        DO UPDATE SET {assignments}

        RETURNING researcher_id;
    """).format(
        columns=sql.SQL(", ").join(
            map(sql.Identifier, insert_fields)
        ),
        placeholders=sql.SQL(", ").join(
            sql.Placeholder() for _ in insert_fields
        ),
        assignments=sql.SQL(", ").join(assignments)
    )

    with conn.cursor() as cursor:
        cursor.execute(query, values)
        return cursor.fetchone()[0]

def update_researcher(
    conn: psycopg.Connection,
    researcher_id: int,
    updates: dict
) -> int:
    """Partially update an existing researcher.

    Args:
        conn: An active PostgreSQL connection.
        researcher_id: The permanent researcher ID.
        updates: Fields and values to update.

    Returns:
        The updated researcher's ID.

    Raises:
        ValueError: If updates are empty or contain invalid fields.
        LookupError: If the researcher does not exist.
    """
    if not updates:
        raise ValueError("No updates provided")

    invalid_fields = set(updates) - set(RESEARCHER_FIELDS)

    if invalid_fields:
        raise ValueError(
            f"Invalid fields: {sorted(invalid_fields)}"
        )

    assignments = [
        sql.SQL("{} = %s").format(sql.Identifier(field))
        for field in updates
    ]

    assignments.append(
        sql.SQL("updated_at = CURRENT_TIMESTAMP")
    )

    query = sql.SQL("""
        UPDATE researchers
        SET {assignments}
        WHERE researcher_id = %s
        RETURNING researcher_id;
    """).format(
        assignments=sql.SQL(", ").join(assignments)
    )

    values = [*updates.values(), researcher_id]

    with conn.cursor() as cursor:
        cursor.execute(query, values)
        result = cursor.fetchone()

        if result is None:
            raise LookupError("Researcher not found")

        return result[0]