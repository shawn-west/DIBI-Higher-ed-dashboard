import pytest
from database import upsert_researcher, update_researcher, upsert_university, get_connection,sync_relationship, load_dataset, delete_embedding
from psycopg.errors import NotNullViolation
from psycopg import sql
from uuid import uuid4

@pytest.fixture
def db_connection():
    conn = get_connection()

    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()

@pytest.fixture
def sample_researcher(db_connection):
    university_id = upsert_university(db_connection, {
        "name": f"Test University {uuid4()}",
        "type": "Private",
        "link": None
    })

    researcher = {
        "researcher_id": 999999,
        "name": "Jane Smith",
        "title": "Assistant Professor",
        "email": "jane@example.com",
        "phone_number": "555-0100"
    }

    upsert_researcher(
        db_connection, researcher, university_id
    )

    return researcher

def test_database_connection():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")

            assert cursor.fetchone() == (1,)


@pytest.fixture
def db_connection():
    conn = get_connection()

    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()

def test_insert_university(db_connection):
    university = {
        "name": "Test University",
        "type": "Private",
        "link": None
    }

    university_id = upsert_university(
        db_connection, university
    )

    assert university_id > 0


def test_university_idempotency(db_connection):
    university = {
        "name": "Test University",
        "type": "Private",
        "link": None
    }

    first_id = upsert_university(db_connection, university)
    second_id = upsert_university(db_connection, university)

    assert first_id == second_id


def test_university_preserves_data(db_connection):
    upsert_university(db_connection, {
        "name": "Test University",
        "type": "Private",
        "link": None
    })

    university_id = upsert_university(db_connection, {
        "name": "Test University",
        "type": None,
        "link": "https://example.com"
    })

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT university_type, university_link
            FROM universities
            WHERE university_id = %s
        """, (university_id,))

        assert cursor.fetchone() == (
            "Private",
            "https://example.com"
        )
def test_insert_researcher(db_connection, sample_researcher):
    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT name, title, email
            FROM researchers
            WHERE researcher_id = %s
        """, (sample_researcher["researcher_id"],))

        assert cursor.fetchone() == (
            "Jane Smith",
            "Assistant Professor",
            "jane@example.com"
        )

def test_partial_update(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    result = update_researcher(
        db_connection,
        researcher_id,
        {"title": "Associate Professor"}
    )

    assert result == researcher_id

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT title, email
            FROM researchers
            WHERE researcher_id = %s
        """, (researcher_id,))

        assert cursor.fetchone() == (
            "Associate Professor",
            "jane@example.com"
        )
def test_null_update(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    update_researcher(
        db_connection,
        researcher_id,
        {"phone_number": None}
    )

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT phone_number
            FROM researchers
            WHERE researcher_id = %s
        """, (researcher_id,))

        assert cursor.fetchone() == (None,)
def test_reject_invalid_update(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    with pytest.raises(ValueError):
        update_researcher(
            db_connection,
            researcher_id,
            {
                "title": "Professor",
                "created_at": "2026-01-01"
            }
        )

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT title
            FROM researchers
            WHERE researcher_id = %s
        """, (researcher_id,))

        assert cursor.fetchone() == ("Assistant Professor",)

def test_empty_update(db_connection, sample_researcher):
    with pytest.raises(ValueError):
        update_researcher(
            db_connection,
            sample_researcher["researcher_id"],
            {}
        )
def test_researcher_idempotency(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT university_id
            FROM researchers
            WHERE researcher_id = %s
        """, (researcher_id,))

        university_id = cursor.fetchone()[0]

    result = upsert_researcher(
        db_connection,
        sample_researcher,
        university_id
    )

    assert result == researcher_id

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM researchers
            WHERE researcher_id = %s
        """, (researcher_id,))

        assert cursor.fetchone() == (1,)
from psycopg.errors import ForeignKeyViolation


def test_invalid_university(db_connection, sample_researcher):
    with pytest.raises(ForeignKeyViolation):
        update_researcher(
            db_connection,
            sample_researcher["researcher_id"],
            {"university_id": -1}
        )
def test_nonexistent_researcher(db_connection):
    with pytest.raises(LookupError):
        update_researcher(
            db_connection,
            -1,
            {"title": "Professor"}
        )
def test_sql_injection(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    malicious_input = "'; DROP TABLE researchers; --"

    update_researcher(
        db_connection,
        researcher_id,
        {"title": malicious_input}
    )

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT title
            FROM researchers
            WHERE researcher_id = %s
        """, (researcher_id,))

        assert cursor.fetchone() == (malicious_input,)

def get_researcher_expertise(conn, researcher_id):
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT e.category_name
            FROM researcher_expertise re
            JOIN expertise e
                ON re.expertise_id = e.expertise_id
            WHERE re.researcher_id = %s
        """, (researcher_id,))

        return {row[0] for row in cursor.fetchall()}

def test_sync_relationship(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    sync_relationship(
        db_connection,
        researcher_id,
        ["Machine Learning", "Robotics"],
        "expertise"
    )

    assert get_researcher_expertise(
        db_connection, researcher_id
    ) == {"Machine Learning", "Robotics"}

def test_replace_relationship(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    sync_relationship(
        db_connection,
        researcher_id,
        ["Machine Learning", "Robotics"],
        "expertise"
    )

    sync_relationship(
        db_connection,
        researcher_id,
        ["Machine Learning", "Cybersecurity"],
        "expertise"
    )

    assert get_researcher_expertise(
        db_connection, researcher_id
    ) == {"Machine Learning", "Cybersecurity"}

def test_duplicate_associations(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    sync_relationship(
        db_connection,
        researcher_id,
        ["Robotics", "Robotics", "Robotics"],
        "expertise"
    )

    with db_connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM researcher_expertise
            WHERE researcher_id = %s
        """, (researcher_id,))

        assert cursor.fetchone() == (1,)

def test_relationship_isolation(db_connection, sample_researcher):
    first_id = sample_researcher["researcher_id"]
    second_id = 999998

    university_id = upsert_university(db_connection, {
        "name": f"Test University {uuid4()}"
    })

    upsert_researcher(
        db_connection,
        {
            "researcher_id": second_id,
            "name": "Second Researcher"
        },
        university_id
    )

    for researcher_id in [first_id, second_id]:
        sync_relationship(
            db_connection,
            researcher_id,
            ["Robotics"],
            "expertise"
        )

    sync_relationship(
        db_connection,
        first_id,
        ["Cybersecurity"],
        "expertise"
    )

    assert get_researcher_expertise(
        db_connection, first_id
    ) == {"Cybersecurity"}

    assert get_researcher_expertise(
        db_connection, second_id
    ) == {"Robotics"}


def test_empty_relationship(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]

    sync_relationship(
        db_connection, researcher_id,
        ["Robotics"], "expertise"
    )

    sync_relationship(
        db_connection, researcher_id,
        [], "expertise"
    )

    assert get_researcher_expertise(
        db_connection, researcher_id
    ) == set()

def test_invalid_relationship(db_connection, sample_researcher):
    with pytest.raises(ValueError):
        sync_relationship(
            db_connection,
            sample_researcher["researcher_id"],
            ["Example"],
            "invalid_table"
        )

def test_relationship_idempotency(db_connection, sample_researcher):
    researcher_id = sample_researcher["researcher_id"]
    values = ["Robotics", "Machine Learning"]

    for _ in range(2):
        sync_relationship(
            db_connection, researcher_id,
            values, "expertise"
        )

    assert get_researcher_expertise(
        db_connection, researcher_id
    ) == set(values)
@pytest.mark.parametrize(
    "relationship_type, value, query",
    [
        (
            "tags",
            "researched",
            """
            SELECT t.tag_name
            FROM researcher_tags rt
            JOIN tags t ON rt.tag_id = t.tag_id
            WHERE rt.researcher_id = %s
            """
        ),
        (
            "pillars",
            "Test Pillar",
            """
            SELECT p.pillar_name
            FROM researcher_pillars rp
            JOIN pillars p ON rp.pillar_id = p.pillar_id
            WHERE rp.researcher_id = %s
            """
        )
    ]
)
def test_relationship_types(
    db_connection,
    sample_researcher,
    relationship_type,
    value,
    query
):
    researcher_id = sample_researcher["researcher_id"]

    sync_relationship(
        db_connection,
        researcher_id,
        [value],
        relationship_type
    )

    with db_connection.cursor() as cursor:
        cursor.execute(query, (researcher_id,))
        assert cursor.fetchall() == [(value,)]

def get_database_snapshot():
    tables = [
        "universities",
        "researchers",
        "expertise",
        "tags",
        "pillars",
        "researcher_expertise",
        "researcher_tags",
        "researcher_pillars"
    ]

    snapshot = {}

    with get_connection() as conn:
        with conn.cursor() as cursor:
            for table in tables:
                cursor.execute(
                    sql.SQL("SELECT * FROM {}").format(
                        sql.Identifier(table)
                    )
                )

                snapshot[table] = set(cursor.fetchall())

    return snapshot

@pytest.mark.parametrize("failure_index", [0, 1, 2])
def test_dataset_atomicity(failure_index):
    before = get_database_snapshot()

    researchers = [
        {
            "researcher_id": 999990 + i,
            "name": f"Test Researcher {i}",
            "university": {
                "name": f"Test University {uuid4()}",
                "type": "Private",
                "link": None
            },
            "expertise_categories": ["Machine Learning"],
            "tags": ["Test Tag"],
            "pillars": ["Test Pillar"]
        }
        for i in range(3)
    ]

    # Deliberately violate the NOT NULL constraint.
    researchers[failure_index]["name"] = None

    with pytest.raises(NotNullViolation):
        load_dataset(researchers)

    after = get_database_snapshot()

    assert before == after
def test_delete_embedding(db_connection):
    """Verify that deleting an embedding preserves other embeddings."""

    researcher_id = 1

    result = delete_embedding(
        db_connection, researcher_id, "key_terms"
    )

    assert result is True

    with db_connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT field_name
            FROM researcher_embeddings
            WHERE researcher_id = %s;
            """,
            (researcher_id,)
        )

        remaining_fields = {
            row[0] for row in cursor.fetchall()
        }

    assert "key_terms" not in remaining_fields
    assert "expertise_categories" in remaining_fields

def test_delete_embedding_nonexistent(db_connection):
    """Verify that deleting a nonexistent embedding returns False."""

    result = delete_embedding(
        db_connection, 1, "self_identified_expertise"
    )

    assert result is False