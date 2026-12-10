from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    AnalyticsEventModel,
    ChatMessageModel,
    ChatSessionModel,
    DocumentChunkModel,
    DocumentModel,
    MessageCitationModel,
)
from app.domain.enums import MessageRole


class ChatRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_sessions(self, user_id: uuid.UUID) -> list[ChatSessionModel]:
        res = await self.session.execute(
            select(ChatSessionModel)
            .where(ChatSessionModel.user_id == user_id)
            .order_by(ChatSessionModel.updated_at.desc())
        )
        return list(res.scalars().all())

    async def get_session(
        self, session_id: uuid.UUID, user_id: uuid.UUID
    ) -> ChatSessionModel | None:
        res = await self.session.execute(
            select(ChatSessionModel).where(
                ChatSessionModel.id == session_id,
                ChatSessionModel.user_id == user_id,
            )
        )
        return res.scalar_one_or_none()

    async def create_session(self, user_id: uuid.UUID, title: str) -> ChatSessionModel:
        chat_session = ChatSessionModel(user_id=user_id, title=title[:200])
        self.session.add(chat_session)
        await self.session.flush()
        return chat_session

    async def get_messages(self, session_id: uuid.UUID) -> list[ChatMessageModel]:
        res = await self.session.execute(
            select(ChatMessageModel)
            .where(ChatMessageModel.session_id == session_id)
            .order_by(ChatMessageModel.created_at.asc())
        )
        return list(res.scalars().all())

    async def create_message(
        self,
        *,
        session_id: uuid.UUID,
        role: MessageRole,
        content: str,
        model_name: str | None = None,
        latency_ms: int | None = None,
    ) -> ChatMessageModel:
        msg = ChatMessageModel(
            session_id=session_id,
            role=role,
            content=content,
            model_name=model_name,
            latency_ms=latency_ms,
        )
        self.session.add(msg)
        await self.session.flush()
        return msg

    async def create_citations(self, citations: list[MessageCitationModel]) -> None:
        if citations:
            self.session.add_all(citations)
            await self.session.flush()

    async def get_citations_for_messages(
        self, message_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, list[dict[str, Any]]]:
        if not message_ids:
            return {}
        res = await self.session.execute(
            select(
                MessageCitationModel.message_id,
                MessageCitationModel.citation_index,
                MessageCitationModel.relevance_score,
                DocumentChunkModel.id,
                DocumentChunkModel.page_number,
                DocumentChunkModel.section_title,
                DocumentChunkModel.content,
                DocumentModel.id,
                DocumentModel.filename,
            )
            .join(DocumentChunkModel, MessageCitationModel.chunk_id == DocumentChunkModel.id)
            .join(DocumentModel, DocumentChunkModel.document_id == DocumentModel.id)
            .where(MessageCitationModel.message_id.in_(message_ids))
            .order_by(MessageCitationModel.citation_index.asc())
        )
        grouped: dict[uuid.UUID, list[dict[str, Any]]] = {}
        for row in res.all():
            (
                msg_id,
                idx,
                score,
                chunk_id,
                page_no,
                section,
                content,
                doc_id,
                filename,
            ) = row
            grouped.setdefault(msg_id, []).append(
                {
                    "index": idx,
                    "chunk_id": str(chunk_id),
                    "document_id": str(doc_id),
                    "filename": filename,
                    "page_number": page_no,
                    "section_title": section,
                    "snippet": content[:400],
                    "relevance_score": score,
                }
            )
        return grouped

    async def get_document_filenames(self, doc_ids: list[uuid.UUID]) -> dict[str, str]:
        if not doc_ids:
            return {}
        res = await self.session.execute(
            select(DocumentModel.id, DocumentModel.filename).where(DocumentModel.id.in_(doc_ids))
        )
        return {str(doc_id): filename for doc_id, filename in res.all()}

    async def log_analytics_event(
        self,
        *,
        user_id: uuid.UUID,
        event_type: str,
        latency_ms: int | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        event = AnalyticsEventModel(
            user_id=user_id,
            event_type=event_type,
            latency_ms=latency_ms,
            event_metadata=metadata or {},
        )
        self.session.add(event)
        await self.session.flush()
