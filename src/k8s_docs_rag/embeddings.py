"""Turn text into vectors with a local Ollama embedding model."""

from typing import Literal

import httpx

EMBEDDING_DIM = 768
# nomic-embed-text was trained with task prefixes: documents and queries are embedded differently.
_PREFIX = {"document": "search_document: ", "query": "search_query: "}


class EmbeddingError(Exception):
    """Raised when the embedding server returns something unusable."""


class OllamaEmbedder:
    """Embeds texts in batches through Ollama's /api/embed endpoint."""

    def __init__(
        self, http: httpx.AsyncClient, base_url: str, model: str, batch_size: int = 32
    ) -> None:
        self._http = http
        self._base_url = base_url
        self._model = model
        self._batch_size = batch_size

    async def embed(
        self, texts: list[str], kind: Literal["document", "query"]
    ) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = [_PREFIX[kind] + text for text in texts[start : start + self._batch_size]]
            response = await self._http.post(
                f"{self._base_url}/api/embed",
                json={
                    "model": self._model,
                    "input": batch,
                    "truncate": False,
                    "options": {"num_ctx": 8192},
                },
            )
            if response.is_error:
                raise EmbeddingError(
                    f"Ollama returned {response.status_code} for model {self._model!r}: "
                    f"{response.text[:300]}"
                )
            batch_vectors: list[list[float]] = response.json()["embeddings"]
            if len(batch_vectors) != len(batch) or any(
                len(v) != EMBEDDING_DIM for v in batch_vectors
            ):
                raise EmbeddingError(f"expected {len(batch)} vectors of size {EMBEDDING_DIM}")
            vectors.extend(batch_vectors)
        return vectors
