from __future__ import annotations

import io
import logging
from dataclasses import dataclass

from pypdf import PdfReader

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class LoadedPage:
    page_number: int
    text: str
    used_ocr: bool = False


def _ocr_page(pdf_bytes: bytes, page_number: int) -> str:
    """Fallback OCR for scanned PDF pages using pdf2image + Tesseract."""
    try:
        import pytesseract
        from pdf2image import convert_from_bytes

        images = convert_from_bytes(
            pdf_bytes,
            first_page=page_number,
            last_page=page_number,
            dpi=200,
        )
        if not images:
            return ""
        return pytesseract.image_to_string(images[0], lang="eng")
    except Exception as exc:  # noqa: BLE001, pragma: no cover - depends on system tesseract/poppler
        logger.warning("OCR fallback failed on page %s: %s", page_number, exc)
        return ""


def load_pdf_pages(pdf_bytes: bytes, min_chars_before_ocr: int = 40) -> list[LoadedPage]:
    """Extract text per page with PyPDF, falling back to OCR on sparse/scanned pages."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages: list[LoadedPage] = []

    for idx, page in enumerate(reader.pages, start=1):
        extracted = (page.extract_text() or "").strip()
        used_ocr = False
        if len(extracted) < min_chars_before_ocr:
            ocr_text = _ocr_page(pdf_bytes, idx).strip()
            if len(ocr_text) > len(extracted):
                extracted = ocr_text
                used_ocr = True

        if extracted:
            pages.append(LoadedPage(page_number=idx, text=extracted, used_ocr=used_ocr))

    return pages
