"""Measure retrieval on the reviewed question set: recall@k and MRR, overall and per kind.

Usage: uv run python evals/run_retrieval.py
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

import httpx
from pydantic import BaseModel

from k8s_docs_rag.chunking import MAX_CHARS
from k8s_docs_rag.config import Settings
from k8s_docs_rag.embeddings import OllamaEmbedder
from k8s_docs_rag.metrics import Rank, mean_reciprocal_rank, recall_at_k
from k8s_docs_rag.store import Hit, connect, search

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "evals" / "datasets" / "questions.jsonl"
RESULTS_DIR = ROOT / "evals" / "results"
K_VALUES = (1, 3, 5, 10, 20, 50)


class Question(BaseModel):
    id: str
    kind: str
    question: str
    expected_answer: str
    source: str
    quote: str


def first_relevant_rank(hits: list[Hit], source: str) -> Rank:
    for rank, hit in enumerate(hits, start=1):
        if hit.path == source:
            return rank
    return None


def table_row(label: str, ranks: list[Rank]) -> str:
    recalls = [f"{recall_at_k(ranks, k):.0%}" for k in K_VALUES]
    cells = [label, str(len(ranks)), *recalls, f"{mean_reciprocal_rank(ranks):.2f}"]
    return "| " + " | ".join(cells) + " |"


async def model_info(http: httpx.AsyncClient, settings: Settings) -> str:
    """Digest and quantization of the embedding model: a tag alone can point to new weights."""
    response = await http.get(f"{settings.ollama_url}/api/tags")
    response.raise_for_status()
    wanted = settings.embedding_model.split(":")[0]
    for model in response.json()["models"]:
        if model["name"].split(":")[0] == wanted:
            quantization = model.get("details", {}).get("quantization_level", "?")
            return f"{model['name']} (digest {model['digest'][:12]}, {quantization})"
    return f"{settings.embedding_model} (not found in Ollama)"


async def main() -> None:
    settings = Settings()
    lines = DATASET.read_text().splitlines()
    questions = [Question.model_validate_json(line) for line in lines if line.strip()]

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=5.0)) as http:
        embedder = OllamaEmbedder(http, settings.ollama_url, settings.embedding_model)
        query_vectors = await embedder.embed([q.question for q in questions], kind="query")
        model = await model_info(http, settings)

    async with await connect(settings) as conn:
        all_hits = [await search(conn, vector, max(K_VALUES)) for vector in query_vectors]

    ranks = [first_relevant_rank(h, q.source) for h, q in zip(all_hits, questions, strict=True)]
    by_kind: dict[str, list[Rank]] = {}
    for question, rank in zip(questions, ranks, strict=True):
        by_kind.setdefault(question.kind, []).append(rank)

    corpus = (ROOT / "corpus.lock").read_text().strip()[:12]
    now = datetime.now()
    header = ["Questions", "n", *[f"R@{k}" for k in K_VALUES], f"MRR@{max(K_VALUES)}"]
    lines_out = [
        f"# Retrieval eval: vector search / {now:%Y-%m-%d %H:%M}",
        "",
        f"- Embedding model: {model}",
        f"- Corpus: {corpus}",
        f"- Chunking: heading-aware, max {MAX_CHARS} chars",
        "- Search: exact cosine distance, no index",
        "",
        "| " + " | ".join(header) + " |",
        "|" + " --- |" * len(header),
        table_row("All", ranks),
        *[table_row(kind, kind_ranks) for kind, kind_ranks in sorted(by_kind.items())],
        "",
        "## Misses (not in the top 5)",
        "",
    ]
    for question, rank, hits in zip(questions, ranks, all_hits, strict=True):
        if rank is None or rank > 5:
            where = f"rank {rank}" if rank else f"not in the top {max(K_VALUES)}"
            lines_out.append(
                f"- `{question.id}` ({question.kind}, {where}): {question.question} "
                f"Expected `{question.source}`, got `{hits[0].path}` first."
            )
    report = "\n".join(lines_out) + "\n"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{now:%Y-%m-%d-%H%M}-retrieval-vector.md"
    out.write_text(report)
    print(report)
    print(f"Saved to {out.relative_to(ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
