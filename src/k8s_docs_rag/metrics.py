"""Retrieval metrics computed from the rank of the first relevant result."""

from collections.abc import Sequence

Rank = int | None  # 1-based rank of the first relevant hit, None when it is missing


def recall_at_k(ranks: Sequence[Rank], k: int) -> float:
    """Share of questions whose first relevant hit is in the top k."""
    return sum(r is not None and r <= k for r in ranks) / len(ranks)


def mean_reciprocal_rank(ranks: Sequence[Rank]) -> float:
    """Mean of 1/rank, counting a miss as 0."""
    return sum(1 / r for r in ranks if r is not None) / len(ranks)
