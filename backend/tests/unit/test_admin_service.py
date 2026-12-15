import io
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, UploadFile
from pydantic import ValidationError

from app.api.schemas import SchemeCreateRequest
from app.services.admin_service import AdminService, _sanitize_filename, _slugify


def test_sanitize_filename_and_slugify() -> None:
    assert _sanitize_filename("../../evil/scheme guide.pdf") == "scheme_guide.pdf"
    assert _sanitize_filename("noext") == "noext.pdf"
    assert _slugify("PM-KISAN Samman Nidhi (2026)") == "pm-kisan-samman-nidhi-2026"


def test_scheme_url_rejects_javascript_scheme() -> None:
    with pytest.raises(ValidationError):
        SchemeCreateRequest(title="Test Scheme", official_url="javascript:alert(1)")


@pytest.mark.asyncio
async def test_upload_document_rejects_non_pdf_and_invalid_signature() -> None:
    session = AsyncMock()
    svc = AdminService(session)
    svc.scheme_repo = MagicMock()
    svc.scheme_repo.get_by_id = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))

    bad_ext = UploadFile(filename="notes.txt", file=io.BytesIO(b"hello"))
    with pytest.raises(HTTPException) as exc1:
        await svc.upload_document(file=bad_ext, scheme_id=uuid.uuid4(), admin_id=uuid.uuid4())
    assert exc1.value.status_code == 400

    bad_sig = UploadFile(filename="fake.pdf", file=io.BytesIO(b"not a pdf"))
    with pytest.raises(HTTPException) as exc2:
        await svc.upload_document(file=bad_sig, scheme_id=uuid.uuid4(), admin_id=uuid.uuid4())
    assert exc2.value.status_code == 400


@pytest.mark.asyncio
async def test_upload_document_rejects_duplicate_hash() -> None:
    session = AsyncMock()
    svc = AdminService(session)
    svc.scheme_repo = MagicMock()
    svc.scheme_repo.get_by_id = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))
    svc.doc_repo = MagicMock()
    svc.doc_repo.get_by_hash = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))

    valid_pdf = UploadFile(filename="guide.pdf", file=io.BytesIO(b"%PDF-1.4 body"))
    with pytest.raises(HTTPException) as exc:
        await svc.upload_document(file=valid_pdf, scheme_id=uuid.uuid4(), admin_id=uuid.uuid4())
    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_upload_document_success_stores_and_enqueues() -> None:
    session = AsyncMock()
    svc = AdminService(session)
    scheme_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    svc.scheme_repo = MagicMock()
    svc.scheme_repo.get_by_id = AsyncMock(return_value=MagicMock(id=scheme_id))
    svc.doc_repo = MagicMock()
    svc.doc_repo.get_by_hash = AsyncMock(return_value=None)
    svc.doc_repo.create = AsyncMock(return_value=MagicMock(id=doc_id))
    svc.storage = MagicMock()
    svc.storage.put_bytes = AsyncMock(return_value="schemes/key.pdf")

    valid_pdf = UploadFile(filename="guide.pdf", file=io.BytesIO(b"%PDF-1.4 body"))
    with patch("app.services.admin_service.enqueue_ingestion_job", new=AsyncMock()) as mock_enq:
        doc = await svc.upload_document(
            file=valid_pdf, scheme_id=scheme_id, admin_id=uuid.uuid4()
        )
        assert doc.id == doc_id
        svc.storage.put_bytes.assert_awaited_once()
        mock_enq.assert_awaited_once_with(doc_id)
