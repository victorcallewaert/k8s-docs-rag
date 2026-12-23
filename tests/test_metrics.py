import pytest

from k8s_docs_rag.metrics import mean_reciprocal_rank, recall_at_k

RANKS = [1, 3, None, 2]


def test_recall_at_k_counts_hits_within_k() -> None:
    assert recall_at_k(RANKS, 1) == 0.25
    assert recall_at_k(RANKS, 3) == 0.75


def test_mrr_counts_misses_as_zero() -> None:
    assert mean_reciprocal_rank(RANKS) == pytest.approx((1 + 1 / 3 + 0 + 1 / 2) / 4)
