"""
Paper CRUD and metadata service — SQLite-compatible (string IDs).
"""
import json
from typing import List, Optional

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.paper import Paper, Chunk, Summary, Citation
from app.schemas.paper import PaperCreate, PaperUpdate


class PaperService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ── Paper CRUD ────────────────────────────────────────────────────────────

    async def create(self, owner_id: str, data: PaperCreate, filename: str,
                     file_path: str, file_size: int) -> Paper:
        paper = Paper(
            owner_id=str(owner_id),
            title=data.title,
            authors=data.authors,
            abstract=data.abstract,
            year=data.year,
            doi=data.doi,
            journal=data.journal,
            keywords=json.dumps(data.keywords) if data.keywords else None,
            filename=filename,
            file_path=file_path,
            file_size=file_size,
            status="pending",
        )
        self.db.add(paper)
        await self.db.flush()
        await self.db.refresh(paper)
        return paper

    async def get_by_id(self, paper_id: str, owner_id: str) -> Optional[Paper]:
        result = await self.db.execute(
            select(Paper).where(Paper.id == str(paper_id), Paper.owner_id == str(owner_id))
        )
        return result.scalar_one_or_none()

    async def get_by_id_any_owner(self, paper_id: str) -> Optional[Paper]:
        result = await self.db.execute(select(Paper).where(Paper.id == str(paper_id)))
        return result.scalar_one_or_none()

    async def list_by_owner(
        self, owner_id: str, page: int = 1, page_size: int = 20,
        status: Optional[str] = None,
    ) -> tuple[List[Paper], int]:
        query = select(Paper).where(Paper.owner_id == str(owner_id))
        if status:
            query = query.where(Paper.status == status)
        query = query.order_by(desc(Paper.created_at))

        count_result = await self.db.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar_one()
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def update(self, paper: Paper, data: PaperUpdate) -> Paper:
        for field, value in data.model_dump(exclude_none=True).items():
            if field == "keywords" and isinstance(value, list):
                value = json.dumps(value)
            setattr(paper, field, value)
        await self.db.flush()
        await self.db.refresh(paper)
        return paper

    async def update_status(self, paper_id: str, status: str,
                            extra: Optional[dict] = None) -> None:
        paper = await self.get_by_id_any_owner(str(paper_id))
        if paper:
            paper.status = status
            if extra:
                for k, v in extra.items():
                    setattr(paper, k, v)
            await self.db.flush()

    async def delete(self, paper: Paper) -> None:
        await self.db.delete(paper)
        await self.db.flush()

    # ── Chunks ────────────────────────────────────────────────────────────────

    async def save_chunks(self, paper_id: str, chunks_data: List[dict]) -> List[Chunk]:
        chunks = [
            Chunk(
                paper_id=str(paper_id),
                content=c["content"],
                chunk_index=c["chunk_index"],
                page_number=c.get("page_number"),
                start_char=c.get("start_char"),
                end_char=c.get("end_char"),
                token_count=c.get("token_count", 0),
                section_title=c.get("section_title"),
                vector_id=c.get("vector_id"),
            )
            for c in chunks_data
        ]
        self.db.add_all(chunks)
        await self.db.flush()
        return chunks

    async def get_chunks(self, paper_id: str) -> List[Chunk]:
        result = await self.db.execute(
            select(Chunk)
            .where(Chunk.paper_id == str(paper_id))
            .order_by(Chunk.chunk_index)
        )
        return list(result.scalars().all())

    # ── Summaries ─────────────────────────────────────────────────────────────

    async def save_summary(self, paper_id: str, summary_type: str,
                           content: str, extra: Optional[dict] = None) -> Summary:
        summary = Summary(
            paper_id=str(paper_id),
            summary_type=summary_type,
            content=content,
            **(extra or {}),
        )
        self.db.add(summary)
        await self.db.flush()
        await self.db.refresh(summary)
        return summary

    async def get_summary(self, paper_id: str,
                          summary_type: str = "full") -> Optional[Summary]:
        result = await self.db.execute(
            select(Summary).where(
                Summary.paper_id == str(paper_id),
                Summary.summary_type == summary_type,
            )
        )
        return result.scalar_one_or_none()

    # ── Citations ─────────────────────────────────────────────────────────────

    async def save_citations(self, paper_id: str,
                             citations_data: List[dict]) -> List[Citation]:
        citations = [
            Citation(
                paper_id=str(paper_id),
                raw_text=c["raw_text"],
                authors=c.get("authors"),
                title=c.get("title"),
                year=c.get("year"),
                journal=c.get("journal"),
                doi=c.get("doi"),
                citation_index=i,
            )
            for i, c in enumerate(citations_data)
        ]
        self.db.add_all(citations)
        await self.db.flush()
        return citations

    async def get_citations(self, paper_id: str) -> List[Citation]:
        result = await self.db.execute(
            select(Citation)
            .where(Citation.paper_id == str(paper_id))
            .order_by(Citation.citation_index)
        )
        return list(result.scalars().all())
