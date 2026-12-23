import json

import httpx
import pytest

from k8s_docs_rag.embeddings import EMBEDDING_DIM, EmbeddingError, OllamaEmbedder


def fake_ollama(dim: int = EMBEDDING_DIM) -> tuple[httpx.AsyncClient, list[dict[str, object]]]:
    calls: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        calls.append(body)
        return httpx.Response(200, json={"embeddings": [[0.1] * dim for _ in body["input"]]})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler)), calls


async def test_documents_and_queries_get_their_task_prefix() -> None:
    http, calls = fake_ollama()
    embedder = OllamaEmbedder(http, "http://ollama", "nomic-embed-text")

    await embedder.embed(["a pod"], kind="document")
    await embedder.embed(["what is a pod?"], kind="query")

    assert calls[0]["input"] == ["search_document: a pod"]
    assert calls[1]["input"] == ["search_query: what is a pod?"]
    assert calls[0]["truncate"] is False


async def test_texts_are_sent_in_batches() -> None:
    http, calls = fake_ollama()
    embedder = OllamaEmbedder(http, "http://ollama", "nomic-embed-text", batch_size=32)

    vectors = await embedder.embed([f"text {i}" for i in range(40)], kind="document")

    assert len(vectors) == 40
    assert [len(call["input"]) for call in calls] == [32, 8]


async def test_wrong_dimension_raises() -> None:
    http, _ = fake_ollama(dim=384)
    embedder = OllamaEmbedder(http, "http://ollama", "other-model")

    with pytest.raises(EmbeddingError):
        await embedder.embed(["text"], kind="document")
