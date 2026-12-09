from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import DocumentModel, SchemeModel
from app.domain.enums import DocumentStatus
from app.repositories.document_repo import DocumentRepository
from app.repositories.qdrant_repo import (
    delete_by_document_id,
    get_collection_points_count,
    get_qdrant_client,
)
from app.repositories.scheme_repo import SchemeRepository
from app.services.storage_service import StorageService
from app.workers.redis_queue import enqueue_ingestion_job, get_queue_depth


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:170] or f"scheme-{uuid.uuid4().hex[:8]}"


class AdminService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.scheme_repo = SchemeRepository(session)
        self.doc_repo = DocumentRepository(session)
        self.storage = StorageService()

    async def create_scheme(self, data: dict[str, Any], admin_id: uuid.UUID) -> SchemeModel:
        slug = data.get("slug") or _slugify(data["title"])
        if await self.scheme_repo.get_by_slug(slug) is not None:
            slug = f"{slug[:160]}-{uuid.uuid4().hex[:6]}"
        data["slug"] = slug
        data["created_by"] = admin_id
        scheme = await self.scheme_repo.create(**data)
        await self.session.commit()
        return scheme

    async def update_scheme(self, scheme_id: uuid.UUID, data: dict[str, Any]) -> SchemeModel:
        scheme = await self.scheme_repo.get_by_id(scheme_id)
        if scheme is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
        updated = await self.scheme_repo.update(scheme, data)
        await self.session.commit()
        return updated

    async def upload_document(
        self, *, file: UploadFile, scheme_id: uuid.UUID, admin_id: uuid.UUID
    ) -> DocumentModel:
        scheme = await self.scheme_repo.get_by_id(scheme_id)
        if scheme is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

        filename = file.filename or "scheme_document.pdf"
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are supported.",
            )

        content = await file.read()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded PDF is empty.",
            )

        file_hash = hashlib.sha256(content).hexdigest()
        existing = await self.doc_repo.get_by_hash(file_hash)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate PDF already uploaded (document_id={existing.id}).",
            )

        storage_key = f"schemes/{scheme_id}/{file_hash}_{filename}"
        await self.storage.put_bytes(storage_key, content)

        doc = await self.doc_repo.create(
            scheme_id=scheme_id,
            filename=filename,
            storage_key=storage_key,
            file_hash=file_hash,
            file_size_bytes=len(content),
            status=DocumentStatus.PENDING,
            uploaded_by=admin_id,
        )
        await self.session.commit()
        await enqueue_ingestion_job(doc.id)
        return doc

    async def list_documents(
        self,
        *,
        status_filter: DocumentStatus | None = None,
        scheme_id: uuid.UUID | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[list[DocumentModel], int]:
        return await self.doc_repo.list_documents(
            status=status_filter, scheme_id=scheme_id, page=page, limit=limit
        )

    async def reindex_document(self, document_id: uuid.UUID) -> DocumentModel:
        doc = await self.doc_repo.get_by_id(document_id)
        if doc is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

        qdrant = get_qdrant_client()
        try:
            await delete_by_document_id(qdrant, doc.id)
        finally:
            await qdrant.close()

        await self.doc_repo.delete_chunks(doc.id)
        doc.status = DocumentStatus.PENDING
        doc.error_message = None
        doc.chunk_count = 0
        await self.session.commit()
        await enqueue_ingestion_job(doc.id)
        return doc

    async def delete_document(self, document_id: uuid.UUID) -> None:
        doc = await self.doc_repo.get_by_id(document_id)
        if doc is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

        qdrant = get_qdrant_client()
        try:
            await delete_by_document_id(qdrant, doc.id)
        finally:
            await qdrant.close()

        await self.storage.delete(doc.storage_key)
        await self.doc_repo.delete_document(doc)
        await self.session.commit()

    async def get_embeddings_status(self) -> dict[str, Any]:
        counts = await self.doc_repo.count_by_status()
        queue_depth = await get_queue_depth()
        qdrant = get_qdrant_client()
        try:
            qdrant_points = await get_collection_points_count(qdrant)
        finally:
            await qdrant.close()

        return {
            "collection_points": qdrant_points,
            "queue_depth": queue_depth,
            "pending_docs": counts[DocumentStatus.PENDING.value],
            "processing_docs": counts[DocumentStatus.PROCESSING.value],
            "indexed_docs": counts[DocumentStatus.INDEXED.value],
            "failed_docs": counts[DocumentStatus.FAILED.value],
        }
