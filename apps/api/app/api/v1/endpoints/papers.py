"""
Paper management endpoints: upload, list, get, update, delete,
summaries, citations, processing status.
"""
import os
import uuid
from pathlib import Path

from fastapi import (
    APIRouter, BackgroundTasks, Depends, File, Form,
    HTTPException, Query, UploadFile, status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser
from app.core.config import settings
from app.db.base import get_db
from app.rag.embeddings import embedding_service
from app.schemas.paper import (
    CitationResponse, PaperListResponse, PaperResponse,
    PaperUpdate, ProcessingStatus, SummaryResponse, UploadResponse,
)
from app.services.paper_service import PaperService
from app.workers.ingestion import ingest_paper

router = APIRouter(prefix="/papers", tags=["Papers"])


# ── Upload ────────────────────────────────────────────────────────────────────

@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_paper(
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    file: UploadFile = File(...),
    title: str = Form(default=""),
) -> UploadResponse:
    """
    Upload a PDF research paper.
    Immediately returns a paper_id; processing happens in the background.
    """
    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted",
        )

    # Read and validate file size
    content = await file.read()
    if len(content) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB}MB",
        )

    # Save file to disk
    upload_dir = Path(settings.UPLOAD_DIR) / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_filename = f"{uuid.uuid4()}_{Path(file.filename).name}"
    file_path = upload_dir / safe_filename

    with open(file_path, "wb") as f:
        f.write(content)

    # Create DB record
    from app.schemas.paper import PaperCreate
    paper_data = PaperCreate(title=title or file.filename.replace(".pdf", ""))
    service = PaperService(db)
    paper = await service.create(
        owner_id=current_user.id,
        data=paper_data,
        filename=file.filename,
        file_path=str(file_path),
        file_size=len(content),
    )

    # Kick off background ingestion
    background_tasks.add_task(
        ingest_paper,
        paper_id=str(paper.id),
        user_id=str(current_user.id),
        file_path=str(file_path),
    )

    return UploadResponse(
        paper_id=paper.id,
        message="Paper uploaded successfully. Processing started.",
        status="pending",
    )


# ── List & Get ────────────────────────────────────────────────────────────────

@router.get("", response_model=PaperListResponse)
async def list_papers(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str = Query(default=None),
) -> PaperListResponse:
    """List all papers owned by the current user."""
    service = PaperService(db)
    papers, total = await service.list_by_owner(
        owner_id=current_user.id,
        page=page,
        page_size=page_size,
        status=status,
    )
    return PaperListResponse(
        papers=[PaperResponse.model_validate(p) for p in papers],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(
    paper_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PaperResponse:
    """Get a single paper by ID."""
    service = PaperService(db)
    paper = await service.get_by_id(paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")
    return PaperResponse.model_validate(paper)


@router.get("/{paper_id}/status", response_model=ProcessingStatus)
async def get_paper_status(
    paper_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ProcessingStatus:
    """Poll the processing status of a paper."""
    service = PaperService(db)
    paper = await service.get_by_id(paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

    progress_map = {"pending": 0, "processing": 50, "ready": 100, "failed": 0}
    return ProcessingStatus(
        paper_id=paper.id,
        status=paper.status,
        progress=progress_map.get(paper.status, 0),
        message=f"Paper is {paper.status}",
    )


# ── Update & Delete ───────────────────────────────────────────────────────────

@router.patch("/{paper_id}", response_model=PaperResponse)
async def update_paper(
    paper_id: str,
    data: PaperUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> PaperResponse:
    """Update paper metadata."""
    service = PaperService(db)
    paper = await service.get_by_id(paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")
    paper = await service.update(paper, data)
    return PaperResponse.model_validate(paper)


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_paper(
    paper_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a paper and all associated data including vectors."""
    service = PaperService(db)
    paper = await service.get_by_id(paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

    # Remove from FAISS index
    embedding_service.delete_paper_vectors(str(current_user.id), str(paper_id))

    # Remove file from disk
    try:
        if os.path.exists(paper.file_path):
            os.remove(paper.file_path)
    except OSError:
        pass

    await service.delete(paper)


# ── Research features ─────────────────────────────────────────────────────────

@router.get("/{paper_id}/summary", response_model=SummaryResponse)
async def get_summary(
    paper_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    summary_type: str = Query(default="full"),
) -> SummaryResponse:
    """Get the AI-generated summary for a paper."""
    service = PaperService(db)
    paper = await service.get_by_id(paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")
    if paper.status != "ready":
        raise HTTPException(
            status_code=status.HTTP_425_TOO_EARLY,
            detail="Paper is still being processed",
        )

    summary = await service.get_summary(paper_id, summary_type)
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Summary not yet available",
        )
    return SummaryResponse.model_validate(summary)


@router.get("/{paper_id}/citations", response_model=list[CitationResponse])
async def get_citations(
    paper_id: str,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> list[CitationResponse]:
    """Get extracted citations for a paper."""
    service = PaperService(db)
    paper = await service.get_by_id(paper_id, current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

    citations = await service.get_citations(paper_id)
    return [CitationResponse.model_validate(c) for c in citations]
