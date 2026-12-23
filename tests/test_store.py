from k8s_docs_rag.store import to_pgvector


def test_vectors_use_pgvector_text_format() -> None:
    assert to_pgvector([0.5, -1.0, 0.125]) == "[0.5,-1.0,0.125]"
