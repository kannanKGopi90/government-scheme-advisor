from __future__ import annotations

from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.core.config import get_settings


def get_gemini_embeddings() -> GoogleGenerativeAIEmbeddings:
    settings = get_settings()
    return GoogleGenerativeAIEmbeddings(
        model=settings.GEMINI_EMBEDDING_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
    )
