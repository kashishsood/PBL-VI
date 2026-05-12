"""
Background PDF ingestion worker.
Runs as an async task: extract → chunk → embed → index → update DB.
"""
import uuid
from typing import Optional

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import AsyncSessionLocal
from app.rag.chunker import DocumentChunker
from app.rag.embeddings import embedding_service
from app.rag.pdf_processor import PDFProcessor
from app.rag.pipeline import rag_pipeline
from app.services.paper_service import PaperService


async def ingest_paper(paper_id: str, user_id: str, file_path: str) -> None:
    """
    Full ingestion pipeline for a single PDF.
    Designed to run as a FastAPI BackgroundTask.

    Steps:
        1. Extract text with PyMuPDF / pdfplumber
        2. Chunk with RecursiveCharacterTextSplitter
        3. Generate embeddings (sentence-transformers)
        4. Index in FAISS
        5. Persist chunks + metadata to PostgreSQL
        6. Generate and store summary
        7. Extract and store citations
        8. Mark paper as 'ready'
    """
    paper_uuid = uuid.UUID(paper_id)
    processor = PDFProcessor()
    chunker = DocumentChunker()

    async with AsyncSessionLocal() as db:
        paper_service = PaperService(db)

        try:
            # ── Step 1: Mark as processing ────────────────────────────────────
            await paper_service.update_status(paper_uuid, "processing")
            await db.commit()
            logger.info(f"[Ingestion] Starting paper {paper_id}")

            # ── Step 2: Extract text ──────────────────────────────────────────
            doc = processor.extract(file_path)
            logger.info(
                f"[Ingestion] Extracted {doc.page_count} pages, "
                f"{doc.word_count} words from '{doc.title}'"
            )

            # ── Step 3: Chunk ─────────────────────────────────────────────────
            chunks = chunker.chunk_document(doc)
            logger.info(f"[Ingestion] Created {len(chunks)} chunks")

            # ── Step 4: Embed + index in FAISS ────────────────────────────────
            vector_ids = embedding_service.index_chunks(
                user_id=user_id,
                paper_id=paper_id,
                chunks=chunks,
            )

            # ── Step 5: Persist chunks to DB ──────────────────────────────────
            chunks_data = [
                {
                    "content": c.content,
                    "chunk_index": c.chunk_index,
                    "page_number": c.page_number,
                    "start_char": c.start_char,
                    "end_char": c.end_char,
                    "token_count": c.token_count,
                    "section_title": c.section_title,
                    "vector_id": vector_ids[i] if i < len(vector_ids) else None,
                }
                for i, c in enumerate(chunks)
            ]
            await paper_service.save_chunks(paper_uuid, chunks_data)

            # ── Step 6: Generate summary ──────────────────────────────────────
            try:
                summary_text = await rag_pipeline.summarize_paper(
                    title=doc.title,
                    authors=doc.authors or "",
                    full_text=doc.full_text,
                )
                await paper_service.save_summary(
                    paper_id=paper_uuid,
                    summary_type="full",
                    content=summary_text,
                )
                logger.info(f"[Ingestion] Summary generated for paper {paper_id}")
            except Exception as e:
                logger.warning(f"[Ingestion] Summary generation failed: {e}")

            # ── Step 7: Extract citations ─────────────────────────────────────
            try:
                citations = await rag_pipeline.extract_citations(doc.full_text)
                if citations:
                    await paper_service.save_citations(paper_uuid, citations)
                    logger.info(
                        f"[Ingestion] Extracted {len(citations)} citations for paper {paper_id}"
                    )
            except Exception as e:
                logger.warning(f"[Ingestion] Citation extraction failed: {e}")

            # ── Step 8: Mark as ready ─────────────────────────────────────────
            await paper_service.update_status(
                paper_uuid,
                "ready",
                extra={
                    "title": doc.title,
                    "authors": doc.authors,
                    "abstract": doc.abstract,
                    "page_count": doc.page_count,
                    "word_count": doc.word_count,
                },
            )
            await db.commit()
            logger.info(f"[Ingestion] Paper {paper_id} is ready ✓")

        except Exception as e:
            logger.error(f"[Ingestion] Failed for paper {paper_id}: {e}", exc_info=True)
            try:
                await paper_service.update_status(paper_uuid, "failed")
                await db.commit()
            except Exception:
                pass
