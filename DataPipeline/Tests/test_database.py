import pytest

from database import get_connection
from database import upsert_university


@pytest.fixture
def db_connection():
    conn = get_connection()

    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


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