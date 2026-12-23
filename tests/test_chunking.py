from k8s_docs_rag.chunking import chunk_page, pack, split_sections
from k8s_docs_rag.corpus import Page


def test_headings_build_a_breadcrumb() -> None:
    text = "## Pods\nAbout pods.\n### Lifecycle\nPhases.\n## Workloads\nAbout workloads."

    assert split_sections(text) == [
        ("Pods", "About pods."),
        ("Pods > Lifecycle", "Phases."),
        ("Workloads", "About workloads."),
    ]


def test_hash_lines_inside_code_blocks_are_not_headings() -> None:
    text = "## Example\nApply this:\n```yaml\n## not a heading\nkind: Pod\n```\nDone."

    sections = split_sections(text)

    assert len(sections) == 1
    assert "## not a heading" in sections[0][1]


def test_text_before_the_first_heading_has_no_heading() -> None:
    assert split_sections("Intro text.\n## First\nBody.")[0] == ("", "Intro text.")


def test_pack_groups_paragraphs_up_to_the_limit() -> None:
    paragraph = "x" * 600
    body = "\n\n".join([paragraph] * 3)

    pieces = pack(body, max_chars=1500)

    assert len(pieces) == 2
    assert all(len(piece) <= 1500 for piece in pieces)


def test_chunks_carry_their_page_and_drop_tiny_pieces() -> None:
    text = "## Big\n" + "y" * 200 + "\n## Tiny\nok"
    page = Page(path="concepts/pods.md", title="Pods", text=text)
    chunks = chunk_page(page)

    assert [c.heading for c in chunks] == ["Big"]
    assert chunks[0].id == "concepts/pods.md#0"
    assert chunks[0].embedding_text().startswith("Pods > Big\n\n")


def test_oversized_list_is_split_between_items() -> None:
    items = "\n".join(f"* item {i}: " + "z" * 90 for i in range(40))

    pieces = pack(items, max_chars=1500)

    assert len(pieces) > 1
    assert all(len(piece) <= 1500 for piece in pieces)
    assert all(piece.startswith("* item") for piece in pieces)


def test_a_single_huge_line_is_cut_by_length() -> None:
    pieces = pack("w" * 4000, max_chars=1500)

    assert [len(piece) for piece in pieces] == [1500, 1500, 1000]
