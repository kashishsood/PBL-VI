"""Pydantic schemas for Chat endpoints."""
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# ── Source / Citation reference returned with AI answers ─────────────────────

class SourceChunk(BaseModel):
    chunk_id: str
    paper_id: str
    paper_title: str
    content: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    similarity_score: float


# ── Chat schemas ──────────────────────────────────────────────────────────────

class ChatCreate(BaseModel):
    title: Optional[str] = "New Chat"
    paper_ids: List[str] = Field(..., min_length=1)
    mode: str = "single"  # single | multi | search


class ChatUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    is_archived: Optional[bool] = None


class ChatResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    paper_ids: Optional[List[str]] = None
    mode: str
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0

    model_config = {"from_attributes": True}

    @field_validator("paper_ids", mode="before")
    @classmethod
    def parse_paper_ids(cls, v):
        """Deserialize JSON string to list."""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, TypeError):
                return []
        return v or []


class ChatListResponse(BaseModel):
    chats: List[ChatResponse]
    total: int


# ── Message schemas ───────────────────────────────────────────────────────────

class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)


class MessageResponse(BaseModel):
    id: uuid.UUID
    chat_id: uuid.UUID
    role: str
    content: str
    sources: Optional[List[SourceChunk]] = None
    confidence: Optional[float] = None
    used_rag: bool
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("sources", mode="before")
    @classmethod
    def parse_sources(cls, v):
        """Deserialize JSON string to list of SourceChunk dicts."""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, TypeError):
                return None
        return v


class ChatHistoryResponse(BaseModel):
    chat: ChatResponse
    messages: List[MessageResponse]


# ── Streaming chunk (SSE payload) ─────────────────────────────────────────────

class StreamChunk(BaseModel):
    type: str  # "token" | "sources" | "done" | "error"
    content: Optional[str] = None
    sources: Optional[List[SourceChunk]] = None
    message_id: Optional[str] = None
    error: Optional[str] = None


# ── Search schemas ────────────────────────────────────────────────────────────

class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    paper_ids: Optional[List[str]] = None  # None = search all user papers
    top_k: int = Field(default=10, ge=1, le=50)
    threshold: float = Field(default=0.3, ge=0.0, le=1.0)


class SemanticSearchResult(BaseModel):
    chunk_id: str
    paper_id: str
    paper_title: str
    content: str
    page_number: Optional[int]
    section_title: Optional[str]
    similarity_score: float
    highlight_ranges: Optional[List[Dict[str, int]]] = None


class SemanticSearchResponse(BaseModel):
    query: str
    results: List[SemanticSearchResult]
    total: int


# ── Research feature schemas ──────────────────────────────────────────────────

class SummarizeRequest(BaseModel):
    paper_id: str
    summary_type: str = "full"  # full | methodology | findings | contributions


class LiteratureReviewRequest(BaseModel):
    paper_ids: List[str] = Field(..., min_length=2)
    focus_topic: Optional[str] = None


class CompareRequest(BaseModel):
    paper_ids: List[str] = Field(..., min_length=2, max_length=5)
    aspects: Optional[List[str]] = None  # e.g. ["methodology", "results", "limitations"]


class ResearchQuestionsRequest(BaseModel):
    paper_id: str
    count: int = Field(default=5, ge=1, le=10)
