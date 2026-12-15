from __future__ import annotations

import hashlib
import re
from collections import Counter

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client.models import SparseVector

from app.core.config import get_settings

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
_STOPWORDS = frozenset(
    {"the", "and", "for", "with", "that", "this", "from", "are", "was", "will", "under", "into"}
)


def get_gemini_embeddings() -> GoogleGenerativeAIEmbeddings:
    settings = get_settings()
    return GoogleGenerativeAIEmbeddings.model_validate(
        {
            "model": settings.GEMINI_EMBEDDING_MODEL,
            "google_api_key": settings.GEMINI_API_KEY,
        }
    )


def build_sparse_vector(text: str) -> SparseVector:
    """Build a deterministic sparse term-frequency vector for Qdrant BM25 hybrid search."""
    tokens = [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOPWORDS]
    if not tokens:
        return SparseVector(indices=[], values=[])

    counts = Counter(tokens)
    hashed_weights: dict[int, float] = {}
    for token, freq in counts.items():
        idx = (
            int(hashlib.blake2b(token.encode("utf-8"), digest_size=4).hexdigest(), 16)
            & 0x7FFFFFFF
        )
        hashed_weights[idx] = hashed_weights.get(idx, 0.0) + float(freq)

    sorted_items = sorted(hashed_weights.items())
    return SparseVector(
        indices=[idx for idx, _ in sorted_items],
        values=[val for _, val in sorted_items],
    )
