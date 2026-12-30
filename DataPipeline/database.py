"""Manage PostgreSQL connections and researcher persistence."""

import os
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from pathlib import Path
from dotenv import load_dotenv
from pgvector.psycopg import register_vector


load_dotenv(Path(__file__).resolve().parent / ".env")

RELATIONSHIP_CONFIG = {
    "expertise": {
        "table": "expertise",
        "id_column": "expertise_id",
        "value_column": "category_name",
        "junction": "researcher_expertise"
    },
    "tags": {
        "table": "tags",
        "id_column": "tag_id",
        "value_column": "tag_name",
        "junction": "researcher_tags"
    },
    "pillars": {
        "table": "pillars",
        "id_column": "pillar_id",
        "value_column": "pillar_name",
        "junction": "researcher_pillars"
    }
}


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
def sync_relationship(
    conn: psycopg.Connection,
    researcher_id: int,
    values: list[str],
    relationship_type: str
) -> None:
    """Replace a researcher's associations for a relationship type.

    Args:
        conn: An active PostgreSQL connection.
        researcher_id: The permanent researcher ID.
        values: The complete list of relationship values.
        relationship_type: Expertise, tags or pillars.

    Raises:
        ValueError: If the relationship type is unsupported.
    """
    if relationship_type not in RELATIONSHIP_CONFIG:
        raise ValueError("Unsupported relationship type")

    config = RELATIONSHIP_CONFIG[relationship_type]

    table = sql.Identifier(config["table"])
    id_column = sql.Identifier(config["id_column"])
    value_column = sql.Identifier(config["value_column"])
    junction = sql.Identifier(config["junction"])

    with conn.cursor() as cursor:
        cursor.execute(
            sql.SQL("""
                DELETE FROM {}
                WHERE researcher_id = %s
            """).format(junction),
            (researcher_id,)
        )

        for value in dict.fromkeys(values):
            cursor.execute(
                sql.SQL("""
                    INSERT INTO {} ({})
                    VALUES (%s)
                    ON CONFLICT ({})
                    DO UPDATE SET {} = EXCLUDED.{}
                    RETURNING {}
                """).format(
                    table,
                    value_column,
                    value_column,
                    value_column,
                    value_column,
                    id_column
                ),
                (value,)
            )

            relationship_id = cursor.fetchone()[0]

            cursor.execute(
                sql.SQL("""
                    INSERT INTO {} (researcher_id, {})
                    VALUES (%s, %s)
                """).format(junction, id_column),
                (researcher_id, relationship_id)
            )
def load_dataset(researchers: list[dict]) -> int:
    """Load validated researchers in a single transaction.

    Args:
        researchers: A list of transformed researcher records.

    Returns:
        The number of successfully committed researchers.

    Raises:
        psycopg.Error: If a database operation fails.
    """
    with get_connection() as conn:
        for researcher in researchers:
            university_id = upsert_university(
                conn, researcher["university"]
            )

            researcher_id = upsert_researcher(
                conn, researcher, university_id
            )

            for field, relationship_type in (
                ("expertise_categories", "expertise"),
                ("tags", "tags"),
                ("pillars", "pillars")
            ):
                sync_relationship(
                    conn,
                    researcher_id,
                    researcher[field],
                    relationship_type
                )

        sync_researcher_sequence(conn)

    return len(researchers)

def sync_researcher_sequence(conn: psycopg.Connection) -> None:
    """Synchronize the researcher identity sequence with existing IDs.

    Args:
        conn: An active PostgreSQL connection.
    """
    with conn.cursor() as cursor:
        cursor.execute("""
            LOCK TABLE researchers IN ACCESS EXCLUSIVE MODE
        """)

        cursor.execute("""
            SELECT MAX(researcher_id)
            FROM researchers
        """)

        max_id = cursor.fetchone()[0]

        if max_id is None:
            return

        cursor.execute("""
            SELECT nextval(
                pg_get_serial_sequence(
                    'researchers', 'researcher_id'
                )
            )
        """)

        sequence_value = cursor.fetchone()[0]

        cursor.execute("""
            SELECT setval(
                pg_get_serial_sequence(
                    'researchers', 'researcher_id'
                ),
                %s,
                true
            )
        """, (max(max_id, sequence_value),))
def get_embedding_sources(conn: psycopg.Connection) -> list[dict]:
    """Retrieve researcher fields required for embedding generation."""

    query = """
        SELECT
            r.researcher_id,
            STRING_AGG(
                e.category_name, ', ' ORDER BY e.category_name
            ) AS expertise_categories,
            r.key_terms,
            r.self_identified_expertise
        FROM researchers r
        LEFT JOIN researcher_expertise re
            ON r.researcher_id = re.researcher_id
        LEFT JOIN expertise e
            ON re.expertise_id = e.expertise_id
        GROUP BY
            r.researcher_id,
            r.key_terms,
            r.self_identified_expertise
        ORDER BY r.researcher_id;
    """

    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(query)
        return cursor.fetchall()
    
def upsert_embeddings(conn: psycopg.Connection,embeddings: list[dict]) -> int:
    """Insert or update researcher embeddings.

    Args:
        conn: An active PostgreSQL connection.
        embeddings: Generated researcher field embeddings.

    Returns:
        Number of embeddings processed.
    """
    register_vector(conn)

    query = """
        INSERT INTO researcher_embeddings (
            researcher_id,
            field_name,
            embedding,
            model_version
        )
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (researcher_id, field_name)
        DO UPDATE SET
            embedding = EXCLUDED.embedding,
            model_version = EXCLUDED.model_version,
            updated_at = CURRENT_TIMESTAMP;
    """

    values = [
        (
            item["researcher_id"],
            item["field_name"],
            item["embedding"],
            item["model_version"]
        )
        for item in embeddings
    ]

    with conn.cursor() as cursor:
        cursor.executemany(query, values)

    return len(values)

def delete_embedding(
    conn: psycopg.Connection,
    researcher_id: int,
    field_name: str
) -> bool:
    """Delete an embedding associated with a researcher field.

    Args:
        conn: An active PostgreSQL connection.
        researcher_id: Unique researcher identifier.
        field_name: Field associated with the embedding.

    Returns:
        Whether an embedding was deleted.
    """
    query = """
        DELETE FROM researcher_embeddings
        WHERE researcher_id = %s
        AND field_name = %s;
    """

    with conn.cursor() as cursor:
        cursor.execute(query, (researcher_id, field_name))
        return cursor.rowcount > 0