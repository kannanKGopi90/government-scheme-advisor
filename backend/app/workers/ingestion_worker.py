from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime

from qdrant_client.models import PointStruct

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database.models import DocumentChunkModel
from app.database.session import AsyncSessionLocal
from app.rag.chunker import chunk_pages
from app.rag.embeddings import build_sparse_vector, get_gemini_embeddings
from app.rag.loader import load_pdf_pages
from app.repositories.document_repo import DocumentRepository
from app.repositories.qdrant_repo import get_qdrant_client, upsert_points
from app.repositories.scheme_repo import SchemeRepository
from app.services.storage_service import StorageService
from app.workers.redis_queue import pop_ingestion_job

logger = logging.getLogger(__name__)


async def process_document(document_id: uuid.UUID) -> None:
    settings = get_settings()
    storage = StorageService()

    async with AsyncSessionLocal() as session:
        doc_repo = DocumentRepository(session)
        scheme_repo = SchemeRepository(session)

        doc = await doc_repo.get_by_id(document_id)
        if doc is None:
            logger.warning("Document %s not found; skipping.", document_id)
            return

        scheme = await scheme_repo.get_by_id(doc.scheme_id)
        if scheme is None:
            await doc_repo.mark_failed(doc, "Parent scheme not found.")
            await session.commit()
            return

        await doc_repo.mark_processing(doc)
        await session.commit()

        try:
            pdf_bytes = await storage.get_bytes(doc.storage_key)
            pages = await asyncio.to_thread(load_pdf_pages, pdf_bytes)
            if not pages:
                raise ValueError("No extractable text or OCR text found in PDF.")

            chunks = await asyncio.to_thread(chunk_pages, pages)
            if not chunks:
                raise ValueError("Document produced zero chunks after cleaning.")

            if not settings.GEMINI_API_KEY:
                raise ValueError("GEMINI_API_KEY is not configured for embedding generation.")

            embedder = get_gemini_embeddings()
            texts = [c.content for c in chunks]
            dense_vectors = await asyncio.to_thread(embedder.embed_documents, texts)

            points: list[PointStruct] = []
            db_chunks: list[DocumentChunkModel] = []

            for chunk, dense_vec in zip(chunks, dense_vectors, strict=True):
                chunk_id = uuid.uuid4()
                point_id = uuid.uuid4()
                sparse_vec = build_sparse_vector(chunk.content)

                payload = {
                    "chunk_id": str(chunk_id),
                    "document_id": str(doc.id),
                    "scheme_id": str(scheme.id),
                    "scheme_title": scheme.title,
                    "level": scheme.level,
                    "state": scheme.state or "all",
                    "eligible_categories": scheme.eligible_categories,
                    "eligible_occupations": scheme.eligible_occupations,
                    "max_income": scheme.max_income,
                    "min_age": scheme.min_age,
                    "max_age": scheme.max_age,
                    "page_number": chunk.page_number,
                    "section_title": chunk.section_title,
                    "is_active": scheme.is_active,
                    "text": chunk.content,
                }
                points.append(
                    PointStruct(
                        id=str(point_id),
                        vector={"dense": dense_vec, "bm25": sparse_vec},
                        payload=payload,
                    )
                )
                db_chunks.append(
                    DocumentChunkModel(
                        id=chunk_id,
                        document_id=doc.id,
                        qdrant_point_id=point_id,
                        chunk_index=chunk.chunk_index,
                        page_number=chunk.page_number,
                        section_title=chunk.section_title,
                        content=chunk.content,
                        token_count=chunk.token_count,
                    )
                )

            qdrant = get_qdrant_client()
            try:
                await upsert_points(qdrant, points)
            finally:
                await qdrant.close()

            await doc_repo.delete_chunks(doc.id)
            await doc_repo.bulk_create_chunks(db_chunks)
            await doc_repo.mark_indexed(
                doc,
                page_count=len(pages),
                chunk_count=len(db_chunks),
                embedding_model=settings.GEMINI_EMBEDDING_MODEL,
                indexed_at=datetime.now(UTC),
            )
            await session.commit()
            logger.info("Indexed document %s (%s chunks).", doc.id, len(db_chunks))
        except Exception as exc:
            logger.exception("Failed to index document %s", doc.id)
            await doc_repo.mark_failed(doc, str(exc))
            await session.commit()


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.LOG_LEVEL)
    logger.info("Ingestion worker started; listening on Redis queue.")
    while True:
        try:
            doc_id = await pop_ingestion_job(timeout_seconds=5)
            if doc_id is not None:
                await process_document(doc_id)
        except Exception:
            logger.exception("Worker loop error; retrying in 5s.")
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
