import pytest

from app.core.config import Settings
from app.rag.chunker import chunk_pages
from app.rag.cleaner import clean_text
from app.rag.embeddings import build_sparse_vector
from app.rag.loader import LoadedPage
from app.services.storage_service import StorageService


def test_clean_text_strips_page_numbers_and_normalizes_whitespace() -> None:
    raw = (
        "ELIGIBILITY CRITERIA\r\n\r\n"
        "1.   Farmers   with  landholding.\n"
        "Page 2 of 10\n\n\n"
        "Benefits apply."
    )
    cleaned = clean_text(raw)
    assert "Page 2 of 10" not in cleaned
    assert "1. Farmers with landholding." in cleaned
    assert "Benefits apply." in cleaned


def test_chunk_pages_preserves_page_and_section_metadata() -> None:
    pages = [
        LoadedPage(
            page_number=3,
            text=(
                "ELIGIBILITY CRITERIA\n"
                "Small and marginal farmers across India are eligible for ₹6,000 per year."
            ),
        )
    ]
    chunks = chunk_pages(pages, chunk_size=200, chunk_overlap=20)
    assert len(chunks) >= 1
    assert chunks[0].page_number == 3
    assert chunks[0].section_title == "ELIGIBILITY CRITERIA"
    assert chunks[0].chunk_index == 0
    assert chunks[0].token_count > 0


def test_build_sparse_vector_is_deterministic() -> None:
    vec1 = build_sparse_vector("PM-KISAN farmer income support scheme Maharashtra")
    vec2 = build_sparse_vector("PM-KISAN farmer income support scheme Maharashtra")
    assert vec1.indices == vec2.indices
    assert vec1.values == vec2.values
    assert len(vec1.indices) > 0


@pytest.mark.asyncio
async def test_storage_service_local_roundtrip_and_traversal_guard(tmp_path) -> None:
    svc = StorageService()
    svc.settings = Settings(LOCAL_STORAGE_DIR=str(tmp_path), STORAGE_BACKEND="local")

    await svc.put_bytes("schemes/1/test.pdf", b"%PDF-1.4 content")
    assert await svc.get_bytes("schemes/1/test.pdf") == b"%PDF-1.4 content"

    await svc.delete("schemes/1/test.pdf")
    assert not (tmp_path / "schemes/1/test.pdf").exists()

    with pytest.raises(ValueError, match="path traversal"):
        svc._safe_local_path("../../etc/passwd")
