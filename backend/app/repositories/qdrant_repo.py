from __future__ import annotations

import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    HnswConfigDiff,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    ScalarQuantization,
    ScalarQuantizationConfig,
    ScalarType,
    SparseVectorParams,
    VectorParams,
)

from app.core.config import get_settings


def get_qdrant_client() -> AsyncQdrantClient:
    settings = get_settings()
    return AsyncQdrantClient(
        url=settings.QDRANT_URL,
        api_key=settings.QDRANT_API_KEY or None,
    )


async def ensure_collection(client: AsyncQdrantClient) -> None:
    """Create the Qdrant hybrid collection and payload indexes if missing."""
    settings = get_settings()
    exists = await client.collection_exists(settings.QDRANT_COLLECTION_NAME)
    if exists:
        return

    await client.create_collection(
        collection_name=settings.QDRANT_COLLECTION_NAME,
        vectors_config={
            "dense": VectorParams(
                size=settings.QDRANT_VECTOR_SIZE,
                distance=Distance.COSINE,
                hnsw_config=HnswConfigDiff(m=16, ef_construct=128, full_scan_threshold=10000),
            )
        },
        sparse_vectors_config={"bm25": SparseVectorParams()},
        quantization_config=ScalarQuantization(
            scalar=ScalarQuantizationConfig(
                type=ScalarType.INT8,
                quantile=0.99,
                always_ram=True,
            )
        ),
    )
    for field_name, schema in [
        ("document_id", PayloadSchemaType.KEYWORD),
        ("scheme_id", PayloadSchemaType.KEYWORD),
        ("level", PayloadSchemaType.KEYWORD),
        ("state", PayloadSchemaType.KEYWORD),
        ("eligible_categories", PayloadSchemaType.KEYWORD),
        ("eligible_occupations", PayloadSchemaType.KEYWORD),
        ("max_income", PayloadSchemaType.INTEGER),
        ("is_active", PayloadSchemaType.BOOL),
    ]:
        await client.create_payload_index(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            field_name=field_name,
            field_schema=schema,
        )


async def upsert_points(client: AsyncQdrantClient, points: list[PointStruct]) -> None:
    if not points:
        return
    settings = get_settings()
    await ensure_collection(client)
    batch_size = 64
    for i in range(0, len(points), batch_size):
        await client.upsert(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            points=points[i : i + batch_size],
            wait=True,
        )


async def delete_by_document_id(client: AsyncQdrantClient, document_id: uuid.UUID) -> None:
    settings = get_settings()
    if not await client.collection_exists(settings.QDRANT_COLLECTION_NAME):
        return
    await client.delete(
        collection_name=settings.QDRANT_COLLECTION_NAME,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=str(document_id)),
                )
            ]
        ),
        wait=True,
    )


async def get_collection_points_count(client: AsyncQdrantClient) -> int:
    settings = get_settings()
    if not await client.collection_exists(settings.QDRANT_COLLECTION_NAME):
        return 0
    info = await client.get_collection(settings.QDRANT_COLLECTION_NAME)
    return int(info.points_count or 0)
