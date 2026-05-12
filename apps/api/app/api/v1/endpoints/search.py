"""
Semantic search endpoint across all user papers.
"""
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser
from app.db.base import get_db
from app.rag.embeddings import embedding_service
from app.schemas.chat import SemanticSearchRequest, SemanticSearchResponse, SemanticSearchResult
from app.services.paper_service import PaperService

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("", response_model=SemanticSearchResponse)
async def semantic_search(
    data: SemanticSearchRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> SemanticSearchResponse:
    """
    Perform semantic search across all (or specified) user papers.
    Returns ranked chunks with similarity scores.
    """
    paper_service = PaperService(db)

    # If paper_ids specified, validate ownership
    if data.paper_ids:
        for pid in data.paper_ids:
            paper = await paper_service.get_by_id(uuid.UUID(pid), current_user.id)
            if not paper:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Paper {pid} not found",
                )

    # Build paper titles map for enrichment
    papers, _ = await paper_service.list_by_owner(current_user.id, page_size=200)
    paper_titles = {str(p.id): p.title for p in papers}

    # Execute semantic search
    results = embedding_service.search(
        user_id=str(current_user.id),
        query=data.query,
        top_k=data.top_k,
        paper_ids=data.paper_ids,
        threshold=data.threshold,
    )

    search_results = [
        SemanticSearchResult(
            chunk_id=str(r.get("faiss_id", "")),
            paper_id=r["paper_id"],
            paper_title=paper_titles.get(r["paper_id"], "Unknown Paper"),
            content=r["content"],
            page_number=r.get("page_number"),
            section_title=r.get("section_title"),
            similarity_score=r["similarity_score"],
        )
        for r in results
    ]

    return SemanticSearchResponse(
        query=data.query,
        results=search_results,
        total=len(search_results),
    )
