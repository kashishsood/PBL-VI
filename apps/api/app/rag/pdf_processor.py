"""
PDF text extraction and cleaning pipeline.
Uses PyMuPDF (fitz) as primary extractor with pdfplumber as fallback.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from loguru import logger


@dataclass
class PageContent:
    page_number: int
    text: str
    word_count: int = 0


@dataclass
class ExtractedDocument:
    title: str
    authors: Optional[str]
    abstract: Optional[str]
    pages: List[PageContent] = field(default_factory=list)
    full_text: str = ""
    page_count: int = 0
    word_count: int = 0
    metadata: dict = field(default_factory=dict)


class PDFProcessor:
    """
    Extracts and cleans text from PDF research papers.
    Attempts PyMuPDF first; falls back to pdfplumber.
    """

    # Regex patterns for common paper sections
    SECTION_PATTERNS = re.compile(
        r"^(abstract|introduction|related work|methodology|methods|"
        r"experiments?|results?|discussion|conclusion|references?|"
        r"acknowledgements?|appendix)\b",
        re.IGNORECASE | re.MULTILINE,
    )

    def extract(self, file_path: str) -> ExtractedDocument:
        """Main entry point — returns a fully extracted document."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {file_path}")

        try:
            return self._extract_with_pymupdf(path)
        except Exception as e:
            logger.warning(f"PyMuPDF failed ({e}), falling back to pdfplumber")
            return self._extract_with_pdfplumber(path)

    # ── PyMuPDF extraction ────────────────────────────────────────────────────

    def _extract_with_pymupdf(self, path: Path) -> ExtractedDocument:
        import fitz  # PyMuPDF

        doc = fitz.open(str(path))
        pages: List[PageContent] = []
        raw_metadata = doc.metadata or {}

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            cleaned = self._clean_text(text)
            if cleaned.strip():
                pages.append(PageContent(
                    page_number=page_num + 1,
                    text=cleaned,
                    word_count=len(cleaned.split()),
                ))

        doc.close()
        return self._build_document(pages, raw_metadata, path.name)

    # ── pdfplumber extraction ─────────────────────────────────────────────────

    def _extract_with_pdfplumber(self, path: Path) -> ExtractedDocument:
        import pdfplumber

        pages: List[PageContent] = []
        with pdfplumber.open(str(path)) as pdf:
            raw_metadata = pdf.metadata or {}
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                cleaned = self._clean_text(text)
                if cleaned.strip():
                    pages.append(PageContent(
                        page_number=i + 1,
                        text=cleaned,
                        word_count=len(cleaned.split()),
                    ))

        return self._build_document(pages, raw_metadata, path.name)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _build_document(
        self, pages: List[PageContent], raw_metadata: dict, filename: str
    ) -> ExtractedDocument:
        full_text = "\n\n".join(p.text for p in pages)
        total_words = sum(p.word_count for p in pages)

        title = (
            raw_metadata.get("title")
            or self._extract_title_heuristic(pages)
            or filename.replace(".pdf", "")
        )
        authors = raw_metadata.get("author") or self._extract_authors_heuristic(pages)
        abstract = self._extract_abstract(full_text)

        return ExtractedDocument(
            title=title.strip(),
            authors=authors,
            abstract=abstract,
            pages=pages,
            full_text=full_text,
            page_count=len(pages),
            word_count=total_words,
            metadata=raw_metadata,
        )

    def _clean_text(self, text: str) -> str:
        """Remove noise: ligatures, excessive whitespace, page numbers."""
        # Fix common PDF ligatures
        replacements = {
            "\ufb01": "fi", "\ufb02": "fl", "\ufb00": "ff",
            "\ufb03": "ffi", "\ufb04": "ffl", "\u2019": "'",
            "\u2018": "'", "\u201c": '"', "\u201d": '"',
            "\u2013": "-", "\u2014": "--",
        }
        for old, new in replacements.items():
            text = text.replace(old, new)

        # Collapse multiple spaces/newlines
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove lone page numbers
        text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)

        return text.strip()

    def _extract_title_heuristic(self, pages: List[PageContent]) -> Optional[str]:
        """Try to extract title from the first page (usually the largest text block)."""
        if not pages:
            return None
        first_page = pages[0].text
        lines = [l.strip() for l in first_page.split("\n") if l.strip()]
        # Title is usually one of the first non-empty lines, reasonably long
        for line in lines[:5]:
            if 10 < len(line) < 200 and not line.lower().startswith("abstract"):
                return line
        return lines[0] if lines else None

    def _extract_authors_heuristic(self, pages: List[PageContent]) -> Optional[str]:
        """Rough heuristic: look for author-like lines near the top of page 1."""
        if not pages:
            return None
        lines = pages[0].text.split("\n")[:20]
        # Authors often appear after the title, before abstract
        for i, line in enumerate(lines):
            if "abstract" in line.lower():
                candidates = lines[1:i]
                if candidates:
                    return "; ".join(l.strip() for l in candidates if l.strip())
        return None

    def _extract_abstract(self, full_text: str) -> Optional[str]:
        """Extract abstract section from full text."""
        match = re.search(
            r"abstract[:\s]*\n?(.*?)(?=\n\s*(?:introduction|keywords?|1\.|i\.))",
            full_text,
            re.IGNORECASE | re.DOTALL,
        )
        if match:
            abstract = match.group(1).strip()
            # Limit to reasonable length
            return abstract[:2000] if len(abstract) > 2000 else abstract
        return None
