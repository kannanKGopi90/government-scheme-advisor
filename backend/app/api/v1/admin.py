from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.api.schemas import (
    DocumentListResponse,
    DocumentResponse,
    EmbeddingsStatusResponse,
    SchemeCreateRequest,
    SchemeResponse,
    SchemeUpdateRequest,
)
from app.database.models import UserModel
from app.database.session import get_db_session
from app.domain.enums import DocumentStatus
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post("/schemes", response_model=SchemeResponse, status_code=status.HTTP_201_CREATED)
async def create_scheme(
    payload: SchemeCreateRequest,
    admin: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> SchemeResponse:
    scheme = await AdminService(session).create_scheme(payload.model_dump(), admin.id)
    return SchemeResponse.model_validate(scheme)


@router.patch("/schemes/{scheme_id}", response_model=SchemeResponse)
async def update_scheme(
    scheme_id: uuid.UUID,
    payload: SchemeUpdateRequest,
    _: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> SchemeResponse:
    scheme = await AdminService(session).update_scheme(
        scheme_id, payload.model_dump(exclude_unset=True)
    )
    return SchemeResponse.model_validate(scheme)


@router.post(
    "/documents/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_document(
    scheme_id: uuid.UUID = Form(...),
    file: UploadFile = File(...),
    admin: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentResponse:
    doc = await AdminService(session).upload_document(
        file=file, scheme_id=scheme_id, admin_id=admin.id
    )
    return DocumentResponse.model_validate(doc)


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    status_filter: DocumentStatus | None = Query(default=None, alias="status"),
    scheme_id: uuid.UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    _: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentListResponse:
    items, total = await AdminService(session).list_documents(
        status_filter=status_filter, scheme_id=scheme_id, page=page, limit=limit
    )
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        limit=limit,
    )


@router.post(
    "/documents/{document_id}/reindex",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def reindex_document(
    document_id: uuid.UUID,
    _: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> DocumentResponse:
    doc = await AdminService(session).reindex_document(document_id)
    return DocumentResponse.model_validate(doc)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    _: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    await AdminService(session).delete_document(document_id)


@router.get("/embeddings/status", response_model=EmbeddingsStatusResponse)
async def embeddings_status(
    _: UserModel = Depends(require_admin),
    session: AsyncSession = Depends(get_db_session),
) -> EmbeddingsStatusResponse:
    stats = await AdminService(session).get_embeddings_status()
    return EmbeddingsStatusResponse(**stats)
