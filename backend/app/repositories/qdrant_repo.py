from __future__ import annotations

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, PayloadSchemaType, SparseVectorParams, VectorParams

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
        vectors_config={"dense": VectorParams(size=768, distance=Distance.COSINE)},
        sparse_vectors_config={"bm25": SparseVectorParams()},
    )
    for field_name, schema in [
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
