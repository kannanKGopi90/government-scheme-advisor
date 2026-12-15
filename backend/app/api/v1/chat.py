from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, rate_limit_chat
from app.api.schemas import (
    ChatMessageRequest,
    ChatMessageResponse,
    ChatSessionCreateRequest,
    ChatSessionResponse,
)
from app.database.models import UserModel
from app.database.session import get_db_session
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["RAG Chat"])


@router.get("/sessions", response_model=list[ChatSessionResponse])
async def list_sessions(
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ChatSessionResponse]:
    sessions = await ChatService(session).list_sessions(current_user.id)
    return [ChatSessionResponse.model_validate(s) for s in sessions]


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session(
    payload: ChatSessionCreateRequest,
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ChatSessionResponse:
    created = await ChatService(session).create_session(current_user.id, payload.title)
    return ChatSessionResponse.model_validate(created)


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
async def get_messages(
    session_id: uuid.UUID,
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ChatMessageResponse]:
    items = await ChatService(session).get_messages_with_citations(session_id, current_user.id)
    return [ChatMessageResponse(**item) for item in items]


@router.post("/sessions/{session_id}/messages", dependencies=[Depends(rate_limit_chat)])
async def send_message(
    session_id: uuid.UUID,
    payload: ChatMessageRequest,
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    stream = ChatService(session).stream_message(
        session_id=session_id,
        user_id=current_user.id,
        content=payload.content,
        use_profile_filters=payload.use_profile_filters,
    )
    return StreamingResponse(
        stream,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
