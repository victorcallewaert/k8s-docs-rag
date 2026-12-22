"""Load and clean Kubernetes docs pages from the pinned corpus."""

import re
from dataclasses import dataclass
from pathlib import Path

_FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_TITLE = re.compile(r"""^title:\s*["']?(.*?)["']?\s*$""", re.MULTILINE)
_TOOLTIP_TEXT = re.compile(r'\{\{<\s*glossary_tooltip\b[^}]*?\btext="([^"]*)"[^}]*\}\}')
_TOOLTIP_ID = re.compile(r'\{\{<\s*glossary_tooltip\b[^}]*?\bterm_id="([^"]*)"[^}]*\}\}')
_SHORTCODE = re.compile(r"\{\{[<%].*?[%>]\}\}", re.DOTALL)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_BLANK_LINES = re.compile(r"\n{3,}")
_HEADING_ANCHOR = re.compile(r"[ \t]*\{#[A-Za-z0-9_-]+\}[ \t]*$", re.MULTILINE)


@dataclass(frozen=True)
class Page:
    """One documentation page, cleaned of site markup."""

    path: str
    title: str
    text: str


def clean(markdown: str) -> str:
    """Remove Hugo shortcodes, comments and heading anchors, keeping glossary words."""
    text = _TOOLTIP_TEXT.sub(r"\1", markdown)
    text = _TOOLTIP_ID.sub(r"\1", text)
    text = _SHORTCODE.sub("", text)
    text = _COMMENT.sub("", text)
    text = _HEADING_ANCHOR.sub("", text)
    return _BLANK_LINES.sub("\n\n", text).strip()


def parse_page(raw: str, path: str) -> Page:
    """Split the YAML front matter from the body and read the title."""
    match = _FRONT_MATTER.match(raw)
    front = match.group(1) if match else ""
    body = raw[match.end() :] if match else raw
    title_match = _TITLE.search(front)
    title = title_match.group(1) if title_match else path
    return Page(path=path, title=title, text=clean(body))


def load_pages(root: Path) -> list[Page]:
    """Load every non-empty Markdown page under root, in a stable order."""
    pages: list[Page] = []
    for file in sorted(root.rglob("*.md")):
        page = parse_page(file.read_text(encoding="utf-8"), file.relative_to(root).as_posix())
        if page.text:
            pages.append(page)
    return pages
