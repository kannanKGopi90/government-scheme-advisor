from __future__ import annotations

import re
import unicodedata

_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_PAGE_NUMBER_LINE_RE = re.compile(
    r"^\s*(page\s*)?\d+\s*(of\s*\d+)?\s*$", re.IGNORECASE | re.MULTILINE
)


def clean_text(raw: str) -> str:
    """Normalize PDF-extracted text while preserving paragraph structure and Devanagari script."""
    text = unicodedata.normalize("NFKC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _PAGE_NUMBER_LINE_RE.sub("", text)
    text = _MULTI_SPACE_RE.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()
