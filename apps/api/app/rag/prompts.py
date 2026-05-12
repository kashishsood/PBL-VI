"""
Carefully engineered prompts for all research assistant tasks.
Grounded in retrieved context to minimize hallucination.
"""

# ── System prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert AI research assistant specializing in academic paper analysis. \
You help researchers understand, analyze, and synthesize scientific literature.

CORE PRINCIPLES:
- Always ground your answers in the provided context excerpts
- Cite specific page numbers and sections when referencing content
- If the context does not contain enough information to answer, say so clearly
- Never fabricate citations, statistics, or claims not present in the context
- Use precise academic language appropriate for the domain
- Structure responses clearly with headers when appropriate"""


# ── RAG QA prompt ─────────────────────────────────────────────────────────────

RAG_QA_TEMPLATE = """You are an expert research assistant. Answer the question based ONLY on the provided context from research papers.

CONTEXT FROM PAPERS:
{context}

CONVERSATION HISTORY:
{history}

QUESTION: {question}

INSTRUCTIONS:
- Answer based strictly on the provided context
- Cite sources using [Paper: <title>, Page <n>] format inline
- If multiple papers are relevant, synthesize their perspectives
- If the context is insufficient, state: "The provided papers do not contain enough information to answer this question fully."
- Be precise, academic, and thorough
- Structure your answer with clear paragraphs

ANSWER:"""


# ── Summarization prompt ──────────────────────────────────────────────────────

SUMMARIZE_TEMPLATE = """You are an expert research assistant. Generate a comprehensive summary of the following research paper.

PAPER TITLE: {title}
AUTHORS: {authors}

PAPER CONTENT:
{context}

Generate a structured summary with the following sections:

## Overview
[2-3 sentence high-level summary]

## Problem Statement
[What problem does this paper address?]

## Methodology
[How did the authors approach the problem?]

## Key Findings
[Bullet list of main results and contributions]

## Limitations
[What are the acknowledged limitations?]

## Significance
[Why does this work matter to the field?]

Be precise and grounded in the paper content. Do not add information not present in the text."""


# ── Key findings extraction ───────────────────────────────────────────────────

FINDINGS_TEMPLATE = """Extract the key findings and contributions from this research paper.

PAPER TITLE: {title}
CONTENT:
{context}

Return a JSON object with this exact structure:
{{
  "key_findings": ["finding 1", "finding 2", ...],
  "contributions": ["contribution 1", "contribution 2", ...],
  "methodology": "brief description of the methodology",
  "datasets": ["dataset 1", ...],
  "metrics": ["metric 1: value", ...]
}}

Extract only information explicitly stated in the paper. Use direct quotes where appropriate."""


# ── Citation extraction prompt ────────────────────────────────────────────────

CITATION_EXTRACTION_TEMPLATE = """Extract all bibliographic references from the following text.

TEXT:
{context}

Return a JSON array where each element has:
{{
  "raw_text": "full citation as it appears",
  "authors": "author names",
  "title": "paper/book title",
  "year": year_as_integer_or_null,
  "journal": "journal or conference name",
  "doi": "DOI if present or null"
}}

Extract ONLY references that appear in the text. Do not invent any."""


# ── Literature review prompt ──────────────────────────────────────────────────

LITERATURE_REVIEW_TEMPLATE = """You are an expert academic writer. Generate a literature review synthesizing the following research papers.

PAPERS:
{papers_context}

FOCUS TOPIC: {focus_topic}

Write a cohesive literature review that:
1. Introduces the research area and its importance
2. Groups papers by theme, methodology, or chronology
3. Highlights agreements, contradictions, and gaps across papers
4. Uses proper academic citation format [Author et al., Year]
5. Concludes with identified research gaps and future directions

The review should be 400-600 words, written in formal academic prose.
Cite specific papers throughout using [Author et al., Year] format."""


# ── Paper comparison prompt ───────────────────────────────────────────────────

COMPARE_TEMPLATE = """Compare and contrast the following research papers across key dimensions.

PAPERS:
{papers_context}

COMPARISON ASPECTS: {aspects}

Provide a structured comparison covering:

## Research Questions
[How do the papers' research questions differ or align?]

## Methodology Comparison
[Compare experimental designs, datasets, and approaches]

## Results & Performance
[Compare quantitative results where available]

## Strengths & Weaknesses
[For each paper, note key strengths and limitations]

## Synthesis
[What can we conclude from reading these papers together?]

Be specific and cite paper titles when making comparisons."""


# ── Research questions generation ────────────────────────────────────────────

RESEARCH_QUESTIONS_TEMPLATE = """Based on this research paper, generate {count} insightful follow-up research questions.

PAPER TITLE: {title}
CONTENT:
{context}

Generate questions that:
- Address gaps or limitations mentioned in the paper
- Extend the methodology to new domains
- Challenge assumptions made by the authors
- Explore practical applications of the findings
- Investigate contradictions with related work

Return as a numbered list. Each question should be specific and researchable."""
