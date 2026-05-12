"""Pydantic schemas for Paper endpoints."""
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PaperBase(BaseModel):
    title: str = Field(..., max_length=500)
    authors: Optional[str] = None
    abstract: Optional[str] = None
    year: Optional[int] = None
    doi: Optional[str] = None
    journal: Optional[str] = None
    keywords: Optional[List[str]] = None


class PaperCreate(PaperBase):
    pass


class PaperUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    authors: Optional[str] = None
    abstract: Optional[str] = None
    year: Optional[int] = None
    doi: Optional[str] = None
    journal: Optional[str] = None
    keywords: Optional[List[str]] = None
    is_public: Optional[bool] = None


class PaperResponse(PaperBase):
    id: uuid.UUID
    owner_id: uuid.UUID
    filename: str
    file_size: int
    page_count: int
    word_count: int
    status: str
    is_public: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaperListResponse(BaseModel):
    papers: List[PaperResponse]
    total: int
    page: int
    page_size: int


class ChunkResponse(BaseModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    content: str
    chunk_index: int
    page_number: Optional[int]
    section_title: Optional[str]
    token_count: int

    model_config = {"from_attributes": True}


class SummaryResponse(BaseModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    summary_type: str
    content: str
    key_findings: Optional[List[str]]
    methodology: Optional[str]
    contributions: Optional[List[str]]
    created_at: datetime

    model_config = {"from_attributes": True}


class CitationResponse(BaseModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    raw_text: str
    authors: Optional[str]
    title: Optional[str]
    year: Optional[int]
    journal: Optional[str]
    doi: Optional[str]
    citation_index: int

    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    paper_id: uuid.UUID
    message: str
    status: str


class ProcessingStatus(BaseModel):
    paper_id: uuid.UUID
    status: str
    progress: int  # 0-100
    message: str
