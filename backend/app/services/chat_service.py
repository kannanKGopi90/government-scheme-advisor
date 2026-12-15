from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.models import ChatSessionModel, MessageCitationModel
from app.domain.enums import MessageRole
from app.rag.chain import extract_valid_citation_indices, stream_rag_answer
from app.rag.query_expander import expand_query
from app.rag.reranker import rerank_chunks
from app.rag.retriever import hybrid_search
from app.repositories.chat_repo import ChatRepository
from app.repositories.profile_repo import ProfileRepository


def _sse_event(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.chat_repo = ChatRepository(session)
        self.profile_repo = ProfileRepository(session)
        self.settings = get_settings()

    async def list_sessions(self, user_id: uuid.UUID) -> list[ChatSessionModel]:
        return await self.chat_repo.list_sessions(user_id)

    async def create_session(self, user_id: uuid.UUID, title: str | None) -> ChatSessionModel:
        chat_session = await self.chat_repo.create_session(
            user_id, title or "New Scheme Inquiry"
        )
        await self.session.commit()
        return chat_session

    async def get_messages_with_citations(
        self, session_id: uuid.UUID, user_id: uuid.UUID
    ) -> list[dict[str, Any]]:
        chat_session = await self.chat_repo.get_session(session_id, user_id)
        if chat_session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

        messages = await self.chat_repo.get_messages(session_id)
        citations_map = await self.chat_repo.get_citations_for_messages([m.id for m in messages])
        return [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "citations": citations_map.get(m.id, []),
                "created_at": m.created_at,
            }
            for m in messages
        ]

    async def stream_message(
        self,
        *,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        content: str,
        use_profile_filters: bool = True,
    ) -> AsyncGenerator[str, None]:
        chat_session = await self.chat_repo.get_session(session_id, user_id)
        if chat_session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

        start_ts = time.perf_counter()
        prior_messages = await self.chat_repo.get_messages(session_id)
        history = [(m.role.value, m.content) for m in prior_messages]

        if chat_session.title == "New Scheme Inquiry" and not prior_messages:
            chat_session.title = content[:60]

        await self.chat_repo.create_message(
            session_id=session_id,
            role=MessageRole.USER,
            content=content,
        )
        await self.session.commit()

        profile = await self.profile_repo.get_by_user_id(user_id) if use_profile_filters else None

        yield _sse_event("status", {"stage": "expanding_query"})
        expanded = await expand_query(content, history)

        yield _sse_event("status", {"stage": "searching"})
        candidates = await hybrid_search(expanded, profile=profile, top_k=25)

        yield _sse_event("status", {"stage": "reranking"})
        top_chunks = rerank_chunks(expanded, candidates, top_k=6)

        yield _sse_event("status", {"stage": "generating"})
        full_answer_parts: list[str] = []
        async for delta in stream_rag_answer(
            question=content,
            chunks=top_chunks,
            profile=profile,
            history=history,
        ):
            full_answer_parts.append(delta)
            yield _sse_event("token", {"delta": delta})

        full_answer = "".join(full_answer_parts)
        latency_ms = int((time.perf_counter() - start_ts) * 1000)

        cited_indices = extract_valid_citation_indices(full_answer, len(top_chunks))
        doc_uuids = [
            uuid.UUID(top_chunks[idx - 1].document_id)
            for idx in cited_indices
            if top_chunks[idx - 1].document_id
        ]
        filename_map = await self.chat_repo.get_document_filenames(doc_uuids)

        citations_payload: list[dict[str, Any]] = []
        db_citations: list[MessageCitationModel] = []

        assistant_msg = await self.chat_repo.create_message(
            session_id=session_id,
            role=MessageRole.ASSISTANT,
            content=full_answer,
            model_name=self.settings.GEMINI_CHAT_MODEL,
            latency_ms=latency_ms,
        )

        for idx in cited_indices:
            chunk = top_chunks[idx - 1]
            citations_payload.append(
                {
                    "index": idx,
                    "chunk_id": chunk.chunk_id,
                    "scheme_title": chunk.scheme_title,
                    "document_id": chunk.document_id,
                    "filename": filename_map.get(chunk.document_id, "scheme_document.pdf"),
                    "page_number": chunk.page_number,
                    "section_title": chunk.section_title,
                    "snippet": chunk.text[:400],
                    "relevance_score": chunk.score,
                }
            )
            if chunk.chunk_id:
                db_citations.append(
                    MessageCitationModel(
                        message_id=assistant_msg.id,
                        chunk_id=uuid.UUID(chunk.chunk_id),
                        citation_index=idx,
                        relevance_score=chunk.score,
                    )
                )

        await self.chat_repo.create_citations(db_citations)
        await self.chat_repo.log_analytics_event(
            user_id=user_id,
            event_type="chat_query",
            latency_ms=latency_ms,
            metadata={"session_id": str(session_id), "citations_count": len(citations_payload)},
        )
        await self.session.commit()

        yield _sse_event("citations", {"citations": citations_payload})
        yield _sse_event(
            "done",
            {"message_id": str(assistant_msg.id), "latency_ms": latency_ms},
        )
