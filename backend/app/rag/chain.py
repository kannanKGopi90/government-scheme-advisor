from __future__ import annotations

import logging
import re
from collections.abc import AsyncGenerator

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.circuit_breaker import gemini_breaker
from app.core.config import get_settings
from app.database.models import UserProfileModel
from app.rag.retriever import RetrievedChunk

logger = logging.getLogger(__name__)
_CITATION_RE = re.compile(r"\[(\d+)\]")

SYSTEM_PROMPT = """You are an AI Government Scheme Advisor for India.
Answer the citizen's question ONLY using the provided official scheme excerpts.
Rules:
1. Cite your sources inline using [1], [2], etc. matching the numbered context blocks.
2. Never invent eligibility rules, benefit amounts, or scheme names not present in the context.
3. If the context does not contain enough information to answer, clearly state that no matching official guidelines were found in the knowledge base.
4. Keep answers structured, clear, and practical (eligibility, benefits, required documents, how to apply when available)."""


def format_context_blocks(chunks: list[RetrievedChunk]) -> str:
    blocks: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        section = f" | Section: {chunk.section_title}" if chunk.section_title else ""
        blocks.append(
            f"[{idx}] Scheme: {chunk.scheme_title} (Page {chunk.page_number}{section})\n{chunk.text}"
        )
    return "\n\n---\n\n".join(blocks)


def format_profile_summary(profile: UserProfileModel | None) -> str:
    if profile is None:
        return "No citizen eligibility profile provided."
    parts = [
        f"State: {profile.state or 'Not specified'}",
        f"Age: {profile.age if profile.age is not None else 'Not specified'}",
        f"Gender: {profile.gender or 'Not specified'}",
        f"Occupation: {profile.occupation or 'Not specified'}",
        f"Annual Income (INR): {profile.annual_income if profile.annual_income is not None else 'Not specified'}",
        f"Category: {profile.category or 'Not specified'}",
    ]
    return " | ".join(parts)


def extract_valid_citation_indices(text: str, max_index: int) -> list[int]:
    """Return unique ordered citation indices [1..max_index] found in assistant output."""
    seen: set[int] = set()
    ordered: list[int] = []
    for match in _CITATION_RE.finditer(text):
        idx = int(match.group(1))
        if 1 <= idx <= max_index and idx not in seen:
            seen.add(idx)
            ordered.append(idx)
    return ordered


async def stream_rag_answer(
    *,
    question: str,
    chunks: list[RetrievedChunk],
    profile: UserProfileModel | None,
    history: list[tuple[str, str]],
) -> AsyncGenerator[str, None]:
    """Stream grounded response tokens from Gemini 2.5 Pro."""
    if not chunks:
        yield (
            "I could not find official scheme guidelines matching your query in the knowledge base. "
            "Please try rephrasing your question or ask an administrator to index the relevant scheme PDF."
        )
        return

    if not gemini_breaker.allow_request():
        yield "The AI service is temporarily experiencing high load. Please try again in 30 seconds."
        return

    settings = get_settings()
    messages: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    for role, content in history[-6:]:
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))

    context_str = format_context_blocks(chunks)
    profile_str = format_profile_summary(profile)
    user_prompt = (
        f"Citizen Profile: {profile_str}\n\n"
        f"Official Scheme Context:\n{context_str}\n\n"
        f"Question: {question}"
    )
    messages.append(HumanMessage(content=user_prompt))

    primary_llm = ChatGoogleGenerativeAI.model_validate(
        {
            "model": settings.GEMINI_CHAT_MODEL,
            "google_api_key": settings.GEMINI_API_KEY,
            "temperature": 0.1,
            "streaming": True,
        }
    )

    emitted_any = False
    try:
        async for chunk in primary_llm.astream(messages):
            delta = chunk.content
            if isinstance(delta, str) and delta:
                emitted_any = True
                yield delta
        gemini_breaker.record_success()
    except Exception as primary_exc:  # noqa: BLE001
        logger.warning(
            "Primary model %s failed (%s); falling back to %s.",
            settings.GEMINI_CHAT_MODEL,
            primary_exc,
            settings.GEMINI_FALLBACK_CHAT_MODEL,
        )
        if emitted_any:
            yield "\n\n"
        fallback_llm = ChatGoogleGenerativeAI.model_validate(
            {
                "model": settings.GEMINI_FALLBACK_CHAT_MODEL,
                "google_api_key": settings.GEMINI_API_KEY,
                "temperature": 0.1,
                "streaming": True,
            }
        )
        try:
            async for chunk in fallback_llm.astream(messages):
                delta = chunk.content
                if isinstance(delta, str) and delta:
                    yield delta
            gemini_breaker.record_success()
        except Exception as fallback_exc:  # noqa: BLE001
            gemini_breaker.record_failure()
            logger.error("Fallback model %s also failed: %s", settings.GEMINI_FALLBACK_CHAT_MODEL, fallback_exc)
            yield "Unable to generate a response right now due to an upstream AI service error."
