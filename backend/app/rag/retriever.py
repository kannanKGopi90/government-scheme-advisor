from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from qdrant_client.models import (
    FieldCondition,
    Filter,
    Fusion,
    FusionQuery,
    MatchAny,
    MatchValue,
    Prefetch,
    Range,
    SearchParams,
)

from app.core.circuit_breaker import qdrant_breaker
from app.core.config import get_settings
from app.database.models import UserProfileModel
from app.rag.embeddings import build_sparse_vector, get_gemini_embeddings
from app.repositories.qdrant_repo import get_qdrant_client

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    scheme_id: str
    scheme_title: str
    page_number: int
    section_title: str | None
    text: str
    score: float


def build_profile_filter(profile: UserProfileModel | None) -> Filter:
    """Build Qdrant payload filter matching active schemes and citizen profile."""
    must_conditions: list[Any] = [
        FieldCondition(key="is_active", match=MatchValue(value=True)),
    ]

    if profile is not None:
        if profile.state:
            must_conditions.append(
                FieldCondition(
                    key="state",
                    match=MatchAny(any=[profile.state, "all"]),
                )
            )
        if profile.annual_income is not None:
            # Allow schemes with no income cap (max_income is null) OR max_income >= user income
            must_conditions.append(
                Filter(
                    should=[
                        FieldCondition(
                            key="max_income",
                            range=Range(gte=profile.annual_income),
                        ),
                        FieldCondition(key="max_income", match=MatchValue(value=0)),
                    ]
                )
            )

    return Filter(must=must_conditions)


async def hybrid_search(
    query: str,
    *,
    profile: UserProfileModel | None = None,
    top_k: int = 25,
) -> list[RetrievedChunk]:
    """Run Qdrant hybrid search (Gemini dense + BM25 sparse with RRF fusion)."""
    if not qdrant_breaker.allow_request():
        logger.warning("Qdrant circuit breaker is OPEN; returning empty candidates.")
        return []

    settings = get_settings()
    embedder = get_gemini_embeddings()
    dense_query = await embedder.aembed_query(query)
    sparse_query = build_sparse_vector(query)
    query_filter = build_profile_filter(profile)

    client = get_qdrant_client()
    try:
        if not await client.collection_exists(settings.QDRANT_COLLECTION_NAME):
            qdrant_breaker.record_success()
            return []

        results = await client.query_points(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            prefetch=[
                Prefetch(query=dense_query, using="dense", limit=top_k, filter=query_filter),
                Prefetch(query=sparse_query, using="bm25", limit=top_k, filter=query_filter),
            ],
            query=FusionQuery(fusion=Fusion.RRF),
            search_params=SearchParams(hnsw_ef=128, exact=False),
            limit=top_k,
            with_payload=True,
        )
        qdrant_breaker.record_success()
    except Exception as exc:  # noqa: BLE001
        qdrant_breaker.record_failure()
        logger.error("Qdrant hybrid_search failed: %s", exc)
        return []
    finally:
        await client.close()

    chunks: list[RetrievedChunk] = []
    for pt in results.points:
        payload = pt.payload or {}
        chunks.append(
            RetrievedChunk(
                chunk_id=str(payload.get("chunk_id", "")),
                document_id=str(payload.get("document_id", "")),
                scheme_id=str(payload.get("scheme_id", "")),
                scheme_title=str(payload.get("scheme_title", "Government Scheme")),
                page_number=int(payload.get("page_number", 1)),
                section_title=payload.get("section_title"),
                text=str(payload.get("text", "")),
                score=float(pt.score),
            )
        )
    return chunks
