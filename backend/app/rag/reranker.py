from __future__ import annotations

import re

from app.rag.retriever import RetrievedChunk

_WORD_RE = re.compile(r"[a-z0-9]{2,}")


def rerank_chunks(
    query: str,
    candidates: list[RetrievedChunk],
    *,
    top_k: int = 6,
) -> list[RetrievedChunk]:
    """Rerank hybrid search candidates using query-term overlap + retrieval score."""
    if not candidates:
        return []

    query_terms = set(_WORD_RE.findall(query.lower()))
    scored: list[tuple[float, RetrievedChunk]] = []

    for chunk in candidates:
        chunk_terms = set(_WORD_RE.findall(chunk.text.lower()))
        overlap = len(query_terms & chunk_terms) / max(1, len(query_terms))
        combined_score = (0.65 * chunk.score) + (0.35 * overlap)
        scored.append((combined_score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:top_k]]
