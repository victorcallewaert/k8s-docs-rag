"""Draft eval questions from the pinned corpus with Claude, for human review.

Usage: uv run python evals/generate_questions.py --pages 25
"""

import argparse
import asyncio
import json
import random
import sys
from pathlib import Path
from typing import Any, Literal

import httpx
from pydantic import BaseModel, ConfigDict

from k8s_docs_rag.config import Settings
from k8s_docs_rag.corpus import Page, load_pages

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evals" / "datasets" / "candidates.jsonl"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
MIN_PAGE_CHARS = 1500
MAX_PAGE_CHARS = 12_000
SEED = 42

PROMPT = """\
You write evaluation questions for a search system over the Kubernetes documentation.
From the page below, write exactly two questions that this page answers:
1. kind "paraphrase": a question a user would ask in their own words, avoiding the \
page's exact terms where possible.
2. kind "exact_term": a question that names a specific field, flag, resource or value \
that appears on the page.
For each, give a short expected answer (one or two sentences) and a quote: one sentence \
copied verbatim from the page that supports the answer. Only use facts stated on this page.
"""


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["paraphrase", "exact_term"]
    question: str
    expected_answer: str
    quote: str


class Candidates(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidates: list[Candidate]


def normalize(text: str) -> str:
    return " ".join(text.split())


async def draft(http: httpx.AsyncClient, settings: Settings, page: Page) -> list[dict[str, Any]]:
    assert settings.anthropic_api_key is not None
    response = await http.post(
        ANTHROPIC_URL,
        headers={
            "x-api-key": settings.anthropic_api_key.get_secret_value(),
            "anthropic-version": "2023-06-01",
        },
        json={
            "model": settings.anthropic_model,
            "max_tokens": 1024,
            "system": PROMPT,
            "messages": [
                {"role": "user", "content": f"# {page.title}\n\n{page.text[:MAX_PAGE_CHARS]}"}
            ],
            "output_config": {
                "format": {"type": "json_schema", "schema": Candidates.model_json_schema()}
            },
        },
    )
    response.raise_for_status()
    data = response.json()
    text = "".join(block["text"] for block in data["content"] if block["type"] == "text")
    page_text = normalize(page.text)
    return [
        {
            **candidate.model_dump(),
            "source": page.path,
            "title": page.title,
            "quote_found": normalize(candidate.quote) in page_text,
        }
        for candidate in Candidates.model_validate_json(text).candidates
    ]


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=25, help="How many pages to sample")
    args = parser.parse_args()

    settings = Settings()
    if settings.anthropic_api_key is None:
        sys.exit("ANTHROPIC_API_KEY is not set")

    pages = [p for p in load_pages(settings.corpus_dir) if len(p.text) >= MIN_PAGE_CHARS]
    sample = random.Random(SEED).sample(pages, k=min(args.pages, len(pages)))

    rows: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=5.0)) as http:
        for i, page in enumerate(sample, start=1):
            print(f"[{i}/{len(sample)}] {page.path}", file=sys.stderr)
            try:
                rows.extend(await draft(http, settings, page))
            except (httpx.HTTPError, ValueError) as exc:
                print(f"  skipped: {type(exc).__name__}: {exc}", file=sys.stderr)

    OUT.write_text("".join(json.dumps(row) + "\n" for row in rows))
    found = sum(row["quote_found"] for row in rows)
    print(f"{len(rows)} candidates, {found} with a verbatim quote -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())
