"""
Intelligent text chunking for research papers.
Uses RecursiveCharacterTextSplitter with metadata retention.
"""
from dataclasses import dataclass
from typing import List, Optional

from langchain.text_splitter import RecursiveCharacterTextSplitter
from loguru import logger

from app.core.config import settings
from app.rag.pdf_processor import ExtractedDocument, PageContent


@dataclass
class TextChunk:
    content: str
    chunk_index: int
    page_number: Optional[int]
    start_char: int
    end_char: int
    token_count: int
    section_title: Optional[str] = None


class DocumentChunker:
    """
    Splits extracted document text into overlapping chunks
    while preserving page number and section metadata.
    """

    SECTION_HEADERS = [
        "abstract", "introduction", "related work", "background",
        "methodology", "methods", "approach", "experiments",
        "experimental setup", "results", "evaluation", "discussion",
        "conclusion", "future work", "references", "acknowledgements",
    ]

    def __init__(
        self,
        chunk_size: int = settings.CHUNK_SIZE,
        chunk_overlap: int = settings.CHUNK_OVERLAP,
    ) -> None:
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
            is_separator_regex=False,
        )

    def chunk_document(self, doc: ExtractedDocument) -> List[TextChunk]:
        """
        Chunk a full document page-by-page to preserve page references.
        Returns a flat list of TextChunk objects.
        """
        all_chunks: List[TextChunk] = []
        chunk_index = 0

        for page in doc.pages:
            page_chunks = self._chunk_page(page, chunk_index)
            all_chunks.extend(page_chunks)
            chunk_index += len(page_chunks)

        logger.info(
            f"Chunked document '{doc.title}' → "
            f"{len(all_chunks)} chunks from {doc.page_count} pages"
        )
        return all_chunks

    def _chunk_page(self, page: PageContent, start_index: int) -> List[TextChunk]:
        """Split a single page into chunks."""
        if not page.text.strip():
            return []

        raw_chunks = self.splitter.split_text(page.text)
        chunks: List[TextChunk] = []
        cursor = 0

        for i, chunk_text in enumerate(raw_chunks):
            # Find approximate character positions
            start = page.text.find(chunk_text, cursor)
            if start == -1:
                start = cursor
            end = start + len(chunk_text)
            cursor = max(cursor, end - len(chunk_text) // 4)  # account for overlap

            section = self._detect_section(chunk_text)
            token_count = self._estimate_tokens(chunk_text)

            chunks.append(TextChunk(
                content=chunk_text.strip(),
                chunk_index=start_index + i,
                page_number=page.page_number,
                start_char=start,
                end_char=end,
                token_count=token_count,
                section_title=section,
            ))

        return chunks

    def _detect_section(self, text: str) -> Optional[str]:
        """Detect which paper section this chunk belongs to."""
        first_line = text.split("\n")[0].lower().strip()
        for header in self.SECTION_HEADERS:
            if first_line.startswith(header):
                return header.title()
        return None

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Rough token estimate: ~4 chars per token."""
        return max(1, len(text) // 4)
