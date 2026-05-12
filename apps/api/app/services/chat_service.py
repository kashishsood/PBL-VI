"""
Chat and Message CRUD service — SQLite-compatible (string IDs, JSON as text).
"""
import json
from typing import List, Optional

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import Chat, Message
from app.schemas.chat import ChatCreate, ChatUpdate


class ChatService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ── Chat CRUD ─────────────────────────────────────────────────────────────

    async def create(self, owner_id: str, data: ChatCreate) -> Chat:
        chat = Chat(
            owner_id=str(owner_id),
            title=data.title or "New Chat",
            paper_ids=json.dumps(data.paper_ids),
            mode=data.mode,
        )
        self.db.add(chat)
        await self.db.flush()
        await self.db.refresh(chat)
        return chat

    async def get_by_id(self, chat_id: str, owner_id: str) -> Optional[Chat]:
        result = await self.db.execute(
            select(Chat).where(Chat.id == str(chat_id), Chat.owner_id == str(owner_id))
        )
        return result.scalar_one_or_none()

    async def list_by_owner(
        self, owner_id: str, page: int = 1, page_size: int = 30
    ) -> tuple[List[Chat], int]:
        query = (
            select(Chat)
            .where(Chat.owner_id == str(owner_id), Chat.is_archived == False)  # noqa: E712
            .order_by(desc(Chat.updated_at))
        )
        count_result = await self.db.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar_one()
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def update(self, chat: Chat, data: ChatUpdate) -> Chat:
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(chat, field, value)
        await self.db.flush()
        await self.db.refresh(chat)
        return chat

    async def delete(self, chat: Chat) -> None:
        await self.db.delete(chat)
        await self.db.flush()

    async def update_title_from_first_message(self, chat: Chat, content: str) -> None:
        if chat.title == "New Chat":
            chat.title = content[:60] + ("..." if len(content) > 60 else "")
            await self.db.flush()

    def get_paper_ids(self, chat: Chat) -> List[str]:
        """Deserialize paper_ids from JSON text."""
        if not chat.paper_ids:
            return []
        try:
            return json.loads(chat.paper_ids)
        except (json.JSONDecodeError, TypeError):
            return []

    # ── Messages ──────────────────────────────────────────────────────────────

    async def add_message(
        self,
        chat_id: str,
        role: str,
        content: str,
        sources: Optional[list] = None,
        confidence: Optional[float] = None,
        used_rag: bool = False,
    ) -> Message:
        msg = Message(
            chat_id=str(chat_id),
            role=role,
            content=content,
            sources=json.dumps(sources) if sources else None,
            confidence=confidence,
            used_rag=used_rag,
        )
        self.db.add(msg)
        await self.db.flush()
        await self.db.refresh(msg)
        return msg

    async def get_messages(self, chat_id: str, limit: int = 50) -> List[Message]:
        result = await self.db.execute(
            select(Message)
            .where(Message.chat_id == str(chat_id))
            .order_by(Message.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_recent_messages(self, chat_id: str, n: int = 10) -> List[Message]:
        result = await self.db.execute(
            select(Message)
            .where(Message.chat_id == str(chat_id))
            .order_by(desc(Message.created_at))
            .limit(n)
        )
        msgs = list(result.scalars().all())
        return list(reversed(msgs))

    async def count_messages(self, chat_id: str) -> int:
        result = await self.db.execute(
            select(func.count()).where(Message.chat_id == str(chat_id))
        )
        return result.scalar_one()
