from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import DocumentChunkModel, DocumentModel
from app.domain.enums import DocumentStatus


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, document_id: uuid.UUID) -> DocumentModel | None:
        res = await self.session.execute(
            select(DocumentModel).where(DocumentModel.id == document_id)
        )
        return res.scalar_one_or_none()

    async def get_by_hash(self, file_hash: str) -> DocumentModel | None:
        res = await self.session.execute(
            select(DocumentModel).where(DocumentModel.file_hash == file_hash)
        )
        return res.scalar_one_or_none()

    async def create(self, **kwargs: Any) -> DocumentModel:
        doc = DocumentModel(**kwargs)
        self.session.add(doc)
        await self.session.flush()
        return doc

    async def list_documents(
        self,
        *,
        status: DocumentStatus | None = None,
        scheme_id: uuid.UUID | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[list[DocumentModel], int]:
        stmt = select(DocumentModel)
        if status is not None:
            stmt = stmt.where(DocumentModel.status == status)
        if scheme_id is not None:
            stmt = stmt.where(DocumentModel.scheme_id == scheme_id)

        total = (
            await self.session.execute(select(func.count()).select_from(stmt.subquery()))
        ).scalar_one()

        stmt = stmt.order_by(DocumentModel.created_at.desc()).offset((page - 1) * limit).limit(limit)
        items = list((await self.session.execute(stmt)).scalars().all())
        return items, total

    async def count_by_status(self) -> dict[str, int]:
        res = await self.session.execute(
            select(DocumentModel.status, func.count()).group_by(DocumentModel.status)
        )
        counts = {s.value: 0 for s in DocumentStatus}
        for doc_status, cnt in res.all():
            counts[doc_status.value] = cnt
        return counts

    async def mark_processing(self, doc: DocumentModel) -> None:
        doc.status = DocumentStatus.PROCESSING
        doc.error_message = None
        await self.session.flush()

    async def mark_indexed(
        self,
        doc: DocumentModel,
        *,
        page_count: int,
        chunk_count: int,
        embedding_model: str,
        indexed_at: datetime,
    ) -> None:
        doc.status = DocumentStatus.INDEXED
        doc.page_count = page_count
        doc.chunk_count = chunk_count
        doc.embedding_model = embedding_model
        doc.indexed_at = indexed_at
        doc.error_message = None
        await self.session.flush()

    async def mark_failed(self, doc: DocumentModel, error_message: str) -> None:
        doc.status = DocumentStatus.FAILED
        doc.error_message = error_message[:2000]
        await self.session.flush()

    async def delete_chunks(self, document_id: uuid.UUID) -> None:
        await self.session.execute(
            delete(DocumentChunkModel).where(DocumentChunkModel.document_id == document_id)
        )
        await self.session.flush()

    async def bulk_create_chunks(self, chunks: list[DocumentChunkModel]) -> None:
        self.session.add_all(chunks)
        await self.session.flush()

    async def delete_document(self, doc: DocumentModel) -> None:
        await self.session.delete(doc)
        await self.session.flush()
