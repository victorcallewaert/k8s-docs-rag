"""Store chunks with their embeddings in Postgres/pgvector and search them."""

from dataclasses import dataclass

from psycopg import AsyncConnection
from psycopg.rows import TupleRow

from k8s_docs_rag.chunking import Chunk
from k8s_docs_rag.config import Settings
from k8s_docs_rag.embeddings import EMBEDDING_DIM

SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    id        text PRIMARY KEY,
    path      text NOT NULL,
    title     text NOT NULL,
    heading   text NOT NULL,
    content   text NOT NULL,
    embedding vector({EMBEDDING_DIM}) NOT NULL
);
"""


@dataclass(frozen=True)
class Hit:
    """One search result, closest first."""

    chunk_id: str
    path: str
    heading: str
    distance: float


def to_pgvector(vector: list[float]) -> str:
    """Format a vector in pgvector's text syntax: [0.1,0.2,...]."""
    return "[" + ",".join(repr(x) for x in vector) + "]"


async def connect(settings: Settings) -> AsyncConnection[TupleRow]:
    if settings.db_password is None:
        raise ValueError("POSTGRES_PASSWORD is not set")
    return await AsyncConnection.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password.get_secret_value(),
    )


async def init_schema(conn: AsyncConnection[TupleRow]) -> None:
    await conn.execute(SCHEMA)


async def replace_all(
    conn: AsyncConnection[TupleRow], chunks: list[Chunk], vectors: list[list[float]]
) -> None:
    """Replace the whole index in one transaction: a failed run keeps the previous index."""
    rows = [
        (c.id, c.path, c.title, c.heading, c.text, to_pgvector(v))
        for c, v in zip(chunks, vectors, strict=True)
    ]
    async with conn.transaction():
        await conn.execute("DELETE FROM chunks")
        async with conn.cursor() as cur:
            await cur.executemany(
                "INSERT INTO chunks (id, path, title, heading, content, embedding) "
                "VALUES (%s, %s, %s, %s, %s, %s::vector)",
                rows,
            )


async def search(conn: AsyncConnection[TupleRow], query_vector: list[float], k: int) -> list[Hit]:
    """Return the k chunks closest to the query, by cosine distance."""
    cur = await conn.execute(
        "SELECT id, path, heading, embedding <=> %s::vector AS distance "
        "FROM chunks ORDER BY distance LIMIT %s",
        (to_pgvector(query_vector), k),
    )
    return [Hit(*row) for row in await cur.fetchall()]
