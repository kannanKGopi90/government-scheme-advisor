from __future__ import annotations

import re
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.cleaner import clean_text
from app.rag.loader import LoadedPage

_HEADING_RE = re.compile(r"^([A-Z][A-Z0-9\s,&:-]{3,60}|\d+\.\s+[A-Z].{3,60})$")


@dataclass(slots=True)
class TextChunk:
    chunk_index: int
    page_number: int
    section_title: str | None
    content: str
    token_count: int


def _detect_section_title(text: str, current_section: str | None) -> str | None:
    for line in text.splitlines()[:5]:
        candidate = line.strip()
        if _HEADING_RE.match(candidate):
            return candidate[:255]
    return current_section


def _estimate_tokens(text: str) -> int:
    # Fast approximation (~4 chars per token) to avoid heavy tokenizer downloads in worker
    return max(1, len(text) // 4)


def chunk_pages(
    pages: list[LoadedPage],
    *,
    chunk_size: int = 1600,
    chunk_overlap: int = 250,
) -> list[TextChunk]:
    """Split cleaned PDF pages into overlapping chunks with page and section metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[TextChunk] = []
    chunk_index = 0
    current_section: str | None = None

    for page in pages:
        cleaned = clean_text(page.text)
        if not cleaned:
            continue
        current_section = _detect_section_title(cleaned, current_section)

        for piece in splitter.split_text(cleaned):
            piece_clean = piece.strip()
            if not piece_clean:
                continue
            current_section = _detect_section_title(piece_clean, current_section)
            chunks.append(
                TextChunk(
                    chunk_index=chunk_index,
                    page_number=page.page_number,
                    section_title=current_section,
                    content=piece_clean,
                    token_count=_estimate_tokens(piece_clean),
                )
            )
            chunk_index += 1

    return chunks
