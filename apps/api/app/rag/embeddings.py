"""
Embedding generation and FAISS vector store management.
One FAISS index per user; chunks are stored with metadata.
"""
import json
import os
import pickle
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np
from loguru import logger
from sentence_transformers import SentenceTransformer

from app.core.config import settings
from app.rag.chunker import TextChunk


class EmbeddingService:
    """
    Manages sentence-transformer embeddings and per-user FAISS indexes.
    Thread-safe for read operations; writes should be serialized per user.
    """

    _model: Optional[SentenceTransformer] = None  # Singleton model

    def __init__(self) -> None:
        self.index_dir = Path(settings.FAISS_INDEX_PATH)
        self.index_dir.mkdir(parents=True, exist_ok=True)

    @property
    def model(self) -> SentenceTransformer:
        if EmbeddingService._model is None:
            logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
            EmbeddingService._model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info("Embedding model loaded")
        return EmbeddingService._model

    # ── Embedding generation ──────────────────────────────────────────────────

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Encode a list of texts → float32 numpy array (N, D)."""
        embeddings = self.model.encode(
            texts,
            batch_size=32,
            show_progress_bar=False,
            normalize_embeddings=True,  # cosine similarity via dot product
            convert_to_numpy=True,
        )
        return embeddings.astype(np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Encode a single query string → (1, D) float32 array."""
        return self.embed_texts([query])

    # ── FAISS index management ────────────────────────────────────────────────

    def _index_path(self, user_id: str) -> Path:
        return self.index_dir / f"user_{user_id}.faiss"

    def _meta_path(self, user_id: str) -> Path:
        return self.index_dir / f"user_{user_id}.meta"

    def _load_index(self, user_id: str) -> Tuple[faiss.Index, List[dict]]:
        """Load existing FAISS index + metadata, or create empty ones."""
        idx_path = self._index_path(user_id)
        meta_path = self._meta_path(user_id)

        if idx_path.exists() and meta_path.exists():
            index = faiss.read_index(str(idx_path))
            with open(meta_path, "rb") as f:
                metadata = pickle.load(f)
        else:
            # Inner-product index (works as cosine after L2 normalization)
            index = faiss.IndexFlatIP(settings.EMBEDDING_DIMENSION)
            metadata = []

        return index, metadata

    def _save_index(self, user_id: str, index: faiss.Index, metadata: List[dict]) -> None:
        faiss.write_index(index, str(self._index_path(user_id)))
        with open(self._meta_path(user_id), "wb") as f:
            pickle.dump(metadata, f)

    # ── Indexing ──────────────────────────────────────────────────────────────

    def index_chunks(
        self,
        user_id: str,
        paper_id: str,
        chunks: List[TextChunk],
    ) -> List[int]:
        """
        Embed chunks and add them to the user's FAISS index.
        Returns the list of FAISS vector IDs assigned to each chunk.
        """
        if not chunks:
            return []

        texts = [c.content for c in chunks]
        embeddings = self.embed_texts(texts)

        index, metadata = self._load_index(user_id)
        start_id = index.ntotal

        index.add(embeddings)

        # Build metadata records aligned with FAISS IDs
        new_meta = [
            {
                "faiss_id": start_id + i,
                "paper_id": paper_id,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "section_title": c.section_title,
                "content": c.content,
            }
            for i, c in enumerate(chunks)
        ]
        metadata.extend(new_meta)
        self._save_index(user_id, index, metadata)

        vector_ids = [start_id + i for i in range(len(chunks))]
        logger.info(
            f"Indexed {len(chunks)} chunks for paper {paper_id} "
            f"(user {user_id}), IDs {start_id}–{start_id + len(chunks) - 1}"
        )
        return vector_ids

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def search(
        self,
        user_id: str,
        query: str,
        top_k: int = settings.TOP_K_RETRIEVAL,
        paper_ids: Optional[List[str]] = None,
        threshold: float = settings.SIMILARITY_THRESHOLD,
    ) -> List[dict]:
        """
        Semantic search over the user's FAISS index.

        Args:
            user_id: Owner of the index.
            query: Natural language query.
            top_k: Maximum results to return.
            paper_ids: If provided, filter results to these papers only.
            threshold: Minimum cosine similarity score.

        Returns:
            List of metadata dicts with added 'similarity_score' key.
        """
        idx_path = self._index_path(user_id)
        if not idx_path.exists():
            return []

        index, metadata = self._load_index(user_id)
        if index.ntotal == 0:
            return []

        query_vec = self.embed_query(query)

        # Retrieve more than top_k to allow post-filtering
        fetch_k = min(top_k * 4, index.ntotal)
        scores, ids = index.search(query_vec, fetch_k)

        results = []
        for score, faiss_id in zip(scores[0], ids[0]):
            if faiss_id < 0 or faiss_id >= len(metadata):
                continue
            if float(score) < threshold:
                continue

            meta = metadata[faiss_id].copy()
            meta["similarity_score"] = float(score)

            # Filter by paper_ids if specified
            if paper_ids and meta["paper_id"] not in paper_ids:
                continue

            results.append(meta)
            if len(results) >= top_k:
                break

        return results

    # ── Deletion ──────────────────────────────────────────────────────────────

    def delete_paper_vectors(self, user_id: str, paper_id: str) -> int:
        """
        Remove all vectors belonging to a paper from the user's index.
        FAISS FlatIP doesn't support in-place deletion, so we rebuild.
        Returns number of vectors removed.
        """
        idx_path = self._index_path(user_id)
        if not idx_path.exists():
            return 0

        index, metadata = self._load_index(user_id)
        keep = [m for m in metadata if m["paper_id"] != paper_id]
        removed = len(metadata) - len(keep)

        if removed == 0:
            return 0

        # Rebuild index from kept vectors
        new_index = faiss.IndexFlatIP(settings.EMBEDDING_DIMENSION)
        if keep:
            texts = [m["content"] for m in keep]
            embeddings = self.embed_texts(texts)
            new_index.add(embeddings)
            # Re-assign FAISS IDs
            for i, m in enumerate(keep):
                m["faiss_id"] = i

        self._save_index(user_id, new_index, keep)
        logger.info(f"Removed {removed} vectors for paper {paper_id} (user {user_id})")
        return removed


# Module-level singleton
embedding_service = EmbeddingService()
