"""Split cleaned pages into heading-aware chunks for retrieval."""

import re
from dataclasses import dataclass

from k8s_docs_rag.corpus import Page

_HEADING = re.compile(r"^(#{2,4})\s+(.+?)\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")

MAX_CHARS = 1500
MIN_CHARS = 80


@dataclass(frozen=True)
class Chunk:
    """A piece of a page, small enough to embed and retrieve on its own."""

    id: str
    path: str
    title: str
    heading: str
    text: str

    def embedding_text(self) -> str:
        """The text sent to the embedding model: where it is, then what it says."""
        location = f"{self.title} > {self.heading}" if self.heading else self.title
        return f"{location}\n\n{self.text}"


def split_sections(text: str) -> list[tuple[str, str]]:
    """Split Markdown into (heading path, body) pairs, ignoring '#' inside code blocks."""
    sections: list[tuple[str, str]] = []
    stack: list[str] = []
    lines: list[str] = []
    in_fence = False

    def flush() -> None:
        body = "\n".join(lines).strip()
        if body:
            sections.append((" > ".join(stack), body))
        lines.clear()

    for line in text.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
        heading = None if in_fence else _HEADING.match(line)
        if heading:
            flush()
            level = len(heading.group(1)) - 2
            del stack[level:]
            stack.append(heading.group(2))
        else:
            lines.append(line)
    flush()
    return sections


def pack(body: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Group paragraphs into pieces of at most max_chars. A longer paragraph stays whole."""
    pieces: list[str] = []
    current = ""
    for paragraph in body.split("\n\n"):
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                pieces.append(current)
            current = paragraph
    if current:
        pieces.append(current)
    return pieces


def chunk_page(page: Page) -> list[Chunk]:
    """Cut one page into chunks, each tagged with its page and heading path."""
    chunks: list[Chunk] = []
    for heading, body in split_sections(page.text):
        for piece in pack(body):
            if len(piece) >= MIN_CHARS:
                chunks.append(
                    Chunk(
                        id=f"{page.path}#{len(chunks)}",
                        path=page.path,
                        title=page.title,
                        heading=heading,
                        text=piece,
                    )
                )
    return chunks
