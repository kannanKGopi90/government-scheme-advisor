from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_ACRONYM_HINTS = {
    "pm-kisan": "Pradhan Mantri Kisan Samman Nidhi farmer income support",
    "pmay": "Pradhan Mantri Awas Yojana housing subsidy",
    "pmjay": "Ayushman Bharat Pradhan Mantri Jan Arogya Yojana health insurance",
    "mudra": "Pradhan Mantri Mudra Yojana MSME micro loan",
    "nsp": "National Scholarship Portal student scholarship",
}


async def expand_query(
    query: str,
    history: list[tuple[str, str]] | None = None,
) -> str:
    """Expand a citizen query with conversation context and Indian scheme terms."""
    settings = get_settings()
    lower_q = query.lower()
    hints = [expanded for abbr, expanded in _ACRONYM_HINTS.items() if abbr in lower_q]

    if not settings.GEMINI_API_KEY:
        return f"{query} {' '.join(hints)}".strip()

    history_text = ""
    if history:
        recent = history[-4:]
        history_text = "\n".join(f"{role}: {content[:300]}" for role, content in recent)

    try:
        llm = ChatGoogleGenerativeAI.model_validate(
            {
                "model": settings.GEMINI_CHAT_MODEL,
                "google_api_key": settings.GEMINI_API_KEY,
                "temperature": 0.0,
            }
        )
        prompt = (
            "Rewrite the user's question into a standalone search query for Indian government "
            "welfare scheme documents. Resolve pronouns using the conversation history and include "
            "relevant official scheme names or eligibility keywords. Return ONLY the rewritten query.\n\n"
            f"Conversation history:\n{history_text or 'None'}\n\n"
            f"User question: {query}"
        )
        response = await llm.ainvoke(
            [
                SystemMessage(content="You are a search query rewriter."),
                HumanMessage(content=prompt),
            ]
        )
        rewritten = str(response.content).strip()
        return rewritten or query
    except Exception as exc:  # noqa: BLE001
        logger.warning("Query expansion fell back to original query: %s", exc)
        return f"{query} {' '.join(hints)}".strip()
