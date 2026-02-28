import os
from typing import Any, Dict, List, Optional

import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://appuser:strongpassword@localhost:5432/embeddingsdb",
)
DEFAULT_LIMIT = int(os.getenv("SEARCH_LIMITS_COUNT", "5"))

_connection: Optional[psycopg.Connection] = None


def get_connection() -> psycopg.Connection:
    global _connection
    if _connection is None or _connection.closed:
        _connection = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        with _connection.cursor() as cur:
            cur.execute("SET statement_timeout = '30s'")
    return _connection


def pg_insert_question(question_id: str, question: str, embedding: List[float]) -> None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO question_embeddings (question_id, question, embedding)
                VALUES (%s, %s, %s::vector)
                ON CONFLICT (question_id)
                DO UPDATE SET question = EXCLUDED.question, embedding = EXCLUDED.embedding
                """,
                (question_id, question, embedding),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def pg_search_similar_questions(query_embedding: List[float], limit: int = DEFAULT_LIMIT) -> List[Dict[str, Any]]:
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT question_id AS "questionId", question
            FROM question_embeddings
            ORDER BY embedding <=> (%s::vector)
            LIMIT %s
            """,
            (query_embedding, limit),
        )
        return list(cur.fetchall())
