from __future__ import annotations

import re
from dataclasses import dataclass

_RAW_CITATION_RE = re.compile(r"\[(\d+)\]")


@dataclass(slots=True)
class EvalMetrics:
    recall_at_k: float
    mrr: float
    citation_precision: float


def compute_recall_and_mrr(
    retrieved_titles: list[str],
    expected_titles: list[str],
    *,
    k: int = 6,
) -> tuple[float, float]:
    """Compute Recall@K and Mean Reciprocal Rank for retrieved scheme titles."""
    if not expected_titles:
        return (1.0 if not retrieved_titles else 0.0), 1.0

    top_k = [t.lower() for t in retrieved_titles[:k]]
    expected_norm = {t.lower() for t in expected_titles}

    hits = sum(1 for exp in expected_norm if any(exp in title for title in top_k))
    recall = hits / len(expected_norm)

    mrr = 0.0
    for rank, title in enumerate(top_k, start=1):
        if any(exp in title for exp in expected_norm):
            mrr = 1.0 / rank
            break

    return round(recall, 4), round(mrr, 4)


def compute_citation_precision(answer: str, num_context_chunks: int) -> float:
    """Verify all [N] markers in an answer point to valid retrieved chunks."""
    found = [int(m.group(1)) for m in _RAW_CITATION_RE.finditer(answer)]
    if not found:
        return 1.0 if num_context_chunks == 0 else 0.0

    valid = sum(1 for idx in found if 1 <= idx <= num_context_chunks)
    return round(valid / len(found), 4)
