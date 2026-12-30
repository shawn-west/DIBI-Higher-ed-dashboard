
import psycopg
from sentence_transformers import SentenceTransformer

def get_embedding_sources(conn: psycopg.Connection) -> list[dict]:
    """Retrieve researcher fields required for embedding generation.

    Args:
        conn: An active PostgreSQL connection.

    Returns:
        Researcher records containing semantic search fields.
    """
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

"""Generate semantic embeddings for researcher expertise."""

EMBEDDING_FIELDS = (
    "expertise_categories",
    "key_terms",
    "self_identified_expertise"
)

MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 32


def prepare_embedding_inputs(researchers: list[dict]) -> list[dict]:
    """Prepare independent text inputs for embedding generation.

    Args:
        researchers: Researcher records retrieved from PostgreSQL.

    Returns:
        Nonempty text inputs with researcher and field identifiers.
    """
    inputs = []

    for researcher in researchers:
        for field in EMBEDDING_FIELDS:
            text = researcher.get(field)

            if text and text.strip():
                inputs.append({
                    "researcher_id": researcher["researcher_id"],
                    "field_name": field,
                    "text": text.strip()
                })

    return inputs
def generate_embeddings(inputs: list[dict]) -> list[dict]:
    """Generate normalized semantic embeddings for prepared inputs.

    Args:
        inputs: Text inputs with researcher and field identifiers.

    Returns:
        Researcher field records containing embedding vectors.
    """
    if not inputs:
        return []

    model = SentenceTransformer(MODEL_NAME)

    texts = [item["text"] for item in inputs]

    vectors = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return [
        {
            "researcher_id": item["researcher_id"],
            "field_name": item["field_name"],
            "embedding": vector,
            "model_version": MODEL_NAME
        }
        for item, vector in zip(inputs, vectors, strict=True)
    ]

if __name__ == "__main__":
    from database import (
    get_connection,
    get_embedding_sources,
    upsert_embeddings
    )
    from collections import Counter

    with get_connection() as conn:
        researchers = get_embedding_sources(conn)

    inputs = prepare_embedding_inputs(researchers)

    print(f"Researchers: {len(researchers)}")
    print(f"Embedding inputs: {len(inputs)}")

    print(Counter(item["field_name"] for item in inputs))
    from time import perf_counter

    start = perf_counter()

    embeddings = generate_embeddings(inputs)

    elapsed = perf_counter() - start

    print(f"Generated embeddings: {len(embeddings)}")
    print(f"Vector dimensions: {len(embeddings[0]['embedding'])}")
    print(f"Execution time: {elapsed:.2f} seconds")

    with get_connection() as conn:
        saved_count = upsert_embeddings(conn, embeddings)

    print(f"Persisted embeddings: {saved_count}")
