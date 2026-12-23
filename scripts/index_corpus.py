"""Chunk the pinned corpus, embed every chunk locally and replace the pgvector index."""

import asyncio
import sys
import time

import httpx

from k8s_docs_rag.chunking import chunk_page
from k8s_docs_rag.config import Settings
from k8s_docs_rag.corpus import load_pages
from k8s_docs_rag.embeddings import OllamaEmbedder
from k8s_docs_rag.store import connect, init_schema, replace_all


async def main() -> None:
    settings = Settings()
    chunks = [c for page in load_pages(settings.corpus_dir) for c in chunk_page(page)]
    print(f"{len(chunks)} chunks to embed with {settings.embedding_model}", file=sys.stderr)

    start = time.perf_counter()
    async with httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=5.0)) as http:
        embedder = OllamaEmbedder(http, settings.ollama_url, settings.embedding_model)
        vectors = await embedder.embed([c.embedding_text() for c in chunks], kind="document")
    print(f"embedded in {time.perf_counter() - start:.0f}s", file=sys.stderr)

    async with await connect(settings) as conn:
        await init_schema(conn)
        await replace_all(conn, chunks, vectors)
    print(f"indexed {len(chunks)} chunks", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
