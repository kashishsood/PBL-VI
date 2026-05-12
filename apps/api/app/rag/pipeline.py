"""
Core RAG pipeline: retrieval → context construction → LLM generation.
Handles both streaming and non-streaming responses with source citations.
"""
import json
import re
import uuid
from typing import AsyncGenerator, List, Optional

from loguru import logger

from app.core.config import settings
from app.rag.embeddings import embedding_service
from app.rag.llm_client import groq_client
from app.rag.prompts import (
    SYSTEM_PROMPT, RAG_QA_TEMPLATE, SUMMARIZE_TEMPLATE,
    FINDINGS_TEMPLATE, CITATION_EXTRACTION_TEMPLATE,
    LITERATURE_REVIEW_TEMPLATE, COMPARE_TEMPLATE,
    RESEARCH_QUESTIONS_TEMPLATE,
)
from app.schemas.chat import SourceChunk


class RAGPipeline:
    """
    Orchestrates the full Retrieval-Augmented Generation pipeline.
    """

    # ── Context building ──────────────────────────────────────────────────────

    def _build_context(self, retrieved: List[dict]) -> tuple[str, List[SourceChunk]]:
        """
        Format retrieved chunks into a context string and source list.
        Returns (context_text, sources).
        """
        context_parts = []
        sources: List[SourceChunk] = []

        for i, chunk in enumerate(retrieved, 1):
            page_ref = f"Page {chunk['page_number']}" if chunk.get("page_number") else "Unknown page"
            section = f" | {chunk['section_title']}" if chunk.get("section_title") else ""
            header = f"[{i}] {chunk.get('paper_title', 'Unknown Paper')} — {page_ref}{section}"
            context_parts.append(f"{header}\n{chunk['content']}")

            sources.append(SourceChunk(
                chunk_id=str(chunk.get("faiss_id", i)),
                paper_id=chunk["paper_id"],
                paper_title=chunk.get("paper_title", "Unknown Paper"),
                content=chunk["content"],
                page_number=chunk.get("page_number"),
                section_title=chunk.get("section_title"),
                similarity_score=chunk.get("similarity_score", 0.0),
            ))

        return "\n\n---\n\n".join(context_parts), sources

    def _build_history(self, messages: List[dict]) -> str:
        """Format conversation history for prompt injection."""
        if not messages:
            return "No previous conversation."
        lines = []
        for msg in messages[-6:]:  # Last 6 messages for context window efficiency
            role = "User" if msg["role"] == "user" else "Assistant"
            lines.append(f"{role}: {msg['content'][:500]}")
        return "\n".join(lines)

    # ── Retrieval ─────────────────────────────────────────────────────────────

    async def retrieve(
        self,
        user_id: str,
        query: str,
        paper_ids: Optional[List[str]] = None,
        paper_titles: Optional[dict] = None,  # {paper_id: title}
        top_k: int = settings.TOP_K_RETRIEVAL,
    ) -> List[dict]:
        """Retrieve relevant chunks and enrich with paper titles."""
        results = embedding_service.search(
            user_id=user_id,
            query=query,
            top_k=top_k,
            paper_ids=paper_ids,
        )
        # Enrich with paper titles if provided
        if paper_titles:
            for r in results:
                r["paper_title"] = paper_titles.get(r["paper_id"], "Unknown Paper")
        return results

    # ── Streaming QA ──────────────────────────────────────────────────────────

    async def stream_answer(
        self,
        user_id: str,
        question: str,
        paper_ids: List[str],
        paper_titles: dict,
        history: List[dict],
    ) -> AsyncGenerator[dict, None]:
        """
        Full RAG pipeline with streaming output.
        Yields dicts: {"type": "sources"|"token"|"done", ...}
        """
        # 1. Retrieve relevant chunks
        retrieved = await self.retrieve(
            user_id=user_id,
            query=question,
            paper_ids=paper_ids,
            paper_titles=paper_titles,
        )

        # 2. Build context and sources
        context, sources = self._build_context(retrieved)
        history_text = self._build_history(history)

        # 3. Emit sources first so the UI can show them immediately
        yield {"type": "sources", "sources": [s.model_dump() for s in sources]}

        # 4. Build prompt
        prompt = RAG_QA_TEMPLATE.format(
            context=context or "No relevant context found in the uploaded papers.",
            history=history_text,
            question=question,
        )

        # 5. Stream LLM response token by token
        full_response = []
        async for token in groq_client.stream(prompt, system=SYSTEM_PROMPT):
            full_response.append(token)
            yield {"type": "token", "content": token}

        yield {"type": "done", "full_content": "".join(full_response)}

    # ── Non-streaming QA ──────────────────────────────────────────────────────

    async def answer(
        self,
        user_id: str,
        question: str,
        paper_ids: List[str],
        paper_titles: dict,
        history: List[dict],
    ) -> tuple[str, List[SourceChunk]]:
        """Non-streaming RAG answer. Returns (answer_text, sources)."""
        retrieved = await self.retrieve(
            user_id=user_id,
            query=question,
            paper_ids=paper_ids,
            paper_titles=paper_titles,
        )
        context, sources = self._build_context(retrieved)
        history_text = self._build_history(history)

        prompt = RAG_QA_TEMPLATE.format(
            context=context or "No relevant context found.",
            history=history_text,
            question=question,
        )
        answer_text = await groq_client.generate(prompt, system=SYSTEM_PROMPT)
        return answer_text, sources

    # ── Summarization ─────────────────────────────────────────────────────────

    async def summarize_paper(
        self, title: str, authors: str, full_text: str
    ) -> str:
        """Generate a structured paper summary."""
        # Use first ~8000 chars to stay within context window
        truncated = full_text[:8000]
        prompt = SUMMARIZE_TEMPLATE.format(
            title=title,
            authors=authors or "Unknown",
            context=truncated,
        )
        return await groq_client.generate(prompt, system=SYSTEM_PROMPT)

    # ── Key findings extraction ───────────────────────────────────────────────

    async def extract_findings(self, title: str, full_text: str) -> dict:
        """Extract structured key findings as JSON."""
        truncated = full_text[:6000]
        prompt = FINDINGS_TEMPLATE.format(title=title, context=truncated)
        raw = await groq_client.generate(prompt)

        try:
            # Extract JSON from response
            json_match = re.search(r"\{.*\}", raw, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except (json.JSONDecodeError, AttributeError):
            logger.warning("Failed to parse findings JSON, returning raw")

        return {"raw": raw}

    # ── Citation extraction ───────────────────────────────────────────────────

    async def extract_citations(self, full_text: str) -> List[dict]:
        """Extract bibliography from paper text."""
        # References are usually at the end
        ref_section = self._extract_references_section(full_text)
        if not ref_section:
            ref_section = full_text[-4000:]

        prompt = CITATION_EXTRACTION_TEMPLATE.format(context=ref_section[:5000])
        raw = await groq_client.generate(prompt)

        try:
            json_match = re.search(r"\[.*\]", raw, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except (json.JSONDecodeError, AttributeError):
            logger.warning("Failed to parse citations JSON")

        return []

    # ── Literature review ─────────────────────────────────────────────────────

    async def generate_literature_review(
        self,
        papers: List[dict],  # [{"title": ..., "abstract": ..., "summary": ...}]
        focus_topic: Optional[str] = None,
    ) -> str:
        """Generate a literature review across multiple papers."""
        papers_context = "\n\n".join(
            f"PAPER {i+1}: {p['title']}\n"
            f"Authors: {p.get('authors', 'Unknown')}\n"
            f"Abstract: {p.get('abstract', 'N/A')}\n"
            f"Summary: {p.get('summary', 'N/A')[:500]}"
            for i, p in enumerate(papers)
        )
        prompt = LITERATURE_REVIEW_TEMPLATE.format(
            papers_context=papers_context,
            focus_topic=focus_topic or "the research area covered by these papers",
        )
        return await groq_client.generate(prompt, system=SYSTEM_PROMPT)

    # ── Paper comparison ──────────────────────────────────────────────────────

    async def compare_papers(
        self,
        papers: List[dict],
        aspects: Optional[List[str]] = None,
    ) -> str:
        """Compare multiple papers across specified aspects."""
        papers_context = "\n\n".join(
            f"PAPER {i+1}: {p['title']}\n"
            f"Authors: {p.get('authors', 'Unknown')}\n"
            f"Abstract: {p.get('abstract', 'N/A')}\n"
            f"Key content: {p.get('summary', p.get('abstract', 'N/A'))[:600]}"
            for i, p in enumerate(papers)
        )
        aspects_str = ", ".join(aspects) if aspects else (
            "methodology, results, contributions, limitations"
        )
        prompt = COMPARE_TEMPLATE.format(
            papers_context=papers_context,
            aspects=aspects_str,
        )
        return await groq_client.generate(prompt, system=SYSTEM_PROMPT)

    # ── Research questions ────────────────────────────────────────────────────

    async def generate_research_questions(
        self, title: str, full_text: str, count: int = 5
    ) -> str:
        """Generate follow-up research questions for a paper."""
        truncated = full_text[:5000]
        prompt = RESEARCH_QUESTIONS_TEMPLATE.format(
            title=title,
            context=truncated,
            count=count,
        )
        return await groq_client.generate(prompt, system=SYSTEM_PROMPT)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_references_section(text: str) -> Optional[str]:
        """Extract the references/bibliography section from paper text."""
        patterns = [
            r"(?i)\breferences\b\s*\n(.*?)$",
            r"(?i)\bbibliography\b\s*\n(.*?)$",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                return match.group(1)
        return None


# Module-level singleton
rag_pipeline = RAGPipeline()
