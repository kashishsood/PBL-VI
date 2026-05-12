"""
Advanced research feature endpoints:
literature review, paper comparison, research questions.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser
from app.db.base import get_db
from app.rag.pipeline import rag_pipeline
from app.schemas.chat import (
    CompareRequest, LiteratureReviewRequest, ResearchQuestionsRequest,
)
from app.services.paper_service import PaperService

router = APIRouter(prefix="/research", tags=["Research"])


@router.post("/literature-review")
async def generate_literature_review(
    data: LiteratureReviewRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Generate a literature review synthesizing multiple papers."""
    paper_service = PaperService(db)
    papers_data = []

    for pid in data.paper_ids:
        paper = await paper_service.get_by_id(pid, current_user.id)
        if not paper:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Paper {pid} not found",
            )
        summary = await paper_service.get_summary(pid)
        papers_data.append({
            "title": paper.title,
            "authors": paper.authors,
            "abstract": paper.abstract,
            "summary": summary.content if summary else None,
        })

    review = await rag_pipeline.generate_literature_review(
        papers=papers_data,
        focus_topic=data.focus_topic,
    )
    return {"literature_review": review, "paper_count": len(papers_data)}


@router.post("/compare")
async def compare_papers(
    data: CompareRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Compare multiple papers across key dimensions."""
    paper_service = PaperService(db)
    papers_data = []

    for pid in data.paper_ids:
        paper = await paper_service.get_by_id(pid, current_user.id)
        if not paper:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Paper {pid} not found",
            )
        summary = await paper_service.get_summary(pid)
        papers_data.append({
            "title": paper.title,
            "authors": paper.authors,
            "abstract": paper.abstract,
            "summary": summary.content if summary else None,
        })

    comparison = await rag_pipeline.compare_papers(
        papers=papers_data,
        aspects=data.aspects,
    )
    return {"comparison": comparison, "paper_count": len(papers_data)}


@router.post("/questions")
async def generate_research_questions(
    data: ResearchQuestionsRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Generate follow-up research questions for a paper."""
    paper_service = PaperService(db)
    paper = await paper_service.get_by_id(data.paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

    chunks = await paper_service.get_chunks(data.paper_id)
    full_text = "\n\n".join(c.content for c in chunks[:20])  # First 20 chunks

    questions = await rag_pipeline.generate_research_questions(
        title=paper.title,
        full_text=full_text,
        count=data.count,
    )
    return {"questions": questions, "paper_id": data.paper_id, "paper_title": paper.title}
