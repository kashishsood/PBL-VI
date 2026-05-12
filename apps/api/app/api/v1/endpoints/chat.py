"""
Chat endpoints: create chat, send message (streaming + non-streaming),
history, list chats, delete.
"""
import json
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser
from app.db.base import get_db
from app.rag.pipeline import rag_pipeline
from app.schemas.chat import (
    ChatCreate, ChatHistoryResponse, ChatListResponse,
    ChatResponse, ChatUpdate, MessageCreate, MessageResponse,
)
from app.services.chat_service import ChatService
from app.services.paper_service import PaperService

router = APIRouter(prefix="/chats", tags=["Chat"])


# ── Chat CRUD ─────────────────────────────────────────────────────────────────

@router.post("", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
async def create_chat(
    data: ChatCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """Create a new chat session linked to one or more papers."""
    # Verify all papers belong to the user
    paper_service = PaperService(db)
    for pid in data.paper_ids:
        paper = await paper_service.get_by_id(pid, current_user.id)
        if not paper:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Paper {pid} not found",
            )
        if paper.status != "ready":
            raise HTTPException(
                status_code=status.HTTP_425_TOO_EARLY,
                detail=f"Paper '{paper.title}' is still being processed",
            )

    chat_service = ChatService(db)
    chat = await chat_service.create(current_user.id, data)
    return ChatResponse.model_validate(chat)


@router.get("", response_model=ChatListResponse)
async def list_chats(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
) -> ChatListResponse:
    """List all active chats for the current user."""
    service = ChatService(db)
    chats, total = await service.list_by_owner(current_user.id, page, page_size)

    chat_responses = []
    for chat in chats:
        count = await service.count_messages(chat.id)
        resp = ChatResponse.model_validate(chat)
        resp.message_count = count
        chat_responses.append(resp)

    return ChatListResponse(chats=chat_responses, total=total)


@router.get("/{chat_id}", response_model=ChatHistoryResponse)
async def get_chat(
    chat_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ChatHistoryResponse:
    """Get a chat with its full message history."""
    service = ChatService(db)
    chat = await service.get_by_id(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")

    messages = await service.get_messages(chat_id)
    return ChatHistoryResponse(
        chat=ChatResponse.model_validate(chat),
        messages=[MessageResponse.model_validate(m) for m in messages],
    )


@router.patch("/{chat_id}", response_model=ChatResponse)
async def update_chat(
    chat_id: str,
    data: ChatUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """Update chat title or archive status."""
    service = ChatService(db)
    chat = await service.get_by_id(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    chat = await service.update(chat, data)
    return ChatResponse.model_validate(chat)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    chat_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a chat and all its messages."""
    service = ChatService(db)
    chat = await service.get_by_id(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")
    await service.delete(chat)


# ── Messaging ─────────────────────────────────────────────────────────────────

@router.post("/{chat_id}/messages/stream")
async def stream_message(
    chat_id: str,
    data: MessageCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    Send a message and receive a streaming SSE response.
    The client receives:
      - data: {"type": "sources", "sources": [...]}
      - data: {"type": "token", "content": "..."}  (repeated)
      - data: {"type": "done", "message_id": "..."}
    """
    chat_service = ChatService(db)
    paper_service = PaperService(db)

    chat = await chat_service.get_by_id(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")

    # Build paper titles map
    paper_ids = chat_service.get_paper_ids(chat)
    paper_titles = {}
    for pid in paper_ids:
        paper = await paper_service.get_by_id(pid, current_user.id)
        if paper:
            paper_titles[pid] = paper.title

    # Save user message
    await chat_service.add_message(chat_id, "user", data.content)
    await chat_service.update_title_from_first_message(chat, data.content)

    # Get conversation history
    history_msgs = await chat_service.get_recent_messages(chat_id, n=10)
    history = [{"role": m.role, "content": m.content} for m in history_msgs[:-1]]

    async def event_stream() -> AsyncGenerator[str, None]:
        full_content = []
        sources_data = []

        try:
            async for chunk in rag_pipeline.stream_answer(
                user_id=str(current_user.id),
                question=data.content,
                paper_ids=paper_ids,
                paper_titles=paper_titles,
                history=history,
            ):
                if chunk["type"] == "sources":
                    sources_data = chunk["sources"]
                    yield f"data: {json.dumps(chunk)}\n\n"
                elif chunk["type"] == "token":
                    full_content.append(chunk["content"])
                    yield f"data: {json.dumps(chunk)}\n\n"
                elif chunk["type"] == "done":
                    # Persist assistant message
                    async with db:
                        msg = await chat_service.add_message(
                            chat_id=chat_id,
                            role="assistant",
                            content="".join(full_content),
                            sources=sources_data,
                            used_rag=bool(sources_data),
                        )
                        await db.commit()
                    yield f"data: {json.dumps({'type': 'done', 'message_id': str(msg.id)})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{chat_id}/messages", response_model=MessageResponse)
async def send_message(
    chat_id: str,
    data: MessageCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """
    Non-streaming message endpoint.
    Returns the complete assistant response in one shot.
    """
    chat_service = ChatService(db)
    paper_service = PaperService(db)

    chat = await chat_service.get_by_id(chat_id, current_user.id)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found")

    paper_ids = chat_service.get_paper_ids(chat)
    paper_titles = {}
    for pid in paper_ids:
        paper = await paper_service.get_by_id(pid, current_user.id)
        if paper:
            paper_titles[pid] = paper.title

    await chat_service.add_message(chat_id, "user", data.content)
    await chat_service.update_title_from_first_message(chat, data.content)

    history_msgs = await chat_service.get_recent_messages(chat_id, n=10)
    history = [{"role": m.role, "content": m.content} for m in history_msgs[:-1]]

    answer, sources = await rag_pipeline.answer(
        user_id=str(current_user.id),
        question=data.content,
        paper_ids=paper_ids,
        paper_titles=paper_titles,
        history=history,
    )

    msg = await chat_service.add_message(
        chat_id=chat_id,
        role="assistant",
        content=answer,
        sources=[s.model_dump() for s in sources],
        used_rag=bool(sources),
    )
    return MessageResponse.model_validate(msg)
