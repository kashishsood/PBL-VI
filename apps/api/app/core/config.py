"""
Application configuration using Pydantic Settings.
All environment variables are validated and typed here.
"""
from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = "AI Research Paper Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    # ── API ───────────────────────────────────────────────────────────────────
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]

    # ── Database — SQLite (no setup needed) ───────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./research_assistant.db"

    # ── JWT Auth ──────────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-this-to-a-very-long-random-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24       # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── File Storage ──────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: List[str] = ["pdf"]

    # ── Vector Store ──────────────────────────────────────────────────────────
    FAISS_INDEX_PATH: str = "./faiss_indexes"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    TOP_K_RETRIEVAL: int = 6
    SIMILARITY_THRESHOLD: float = 0.3

    # ── Groq LLM ──────────────────────────────────────────────────────────────
    # Free API key: https://console.groq.com  (no credit card required)
    GROQ_API_KEY: str = ""
    # Available free models (pick one):
    #   llama3-8b-8192        — fast, great for most tasks
    #   llama3-70b-8192       — smarter, still free
    #   mixtral-8x7b-32768    — 32k context window, ideal for long papers
    #   gemma2-9b-it          — Google Gemma 2
    GROQ_MODEL: str = "llama3-70b-8192"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 2048

    # ── Chunking ──────────────────────────────────────────────────────────────
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance — call this everywhere."""
    return Settings()


settings = get_settings()
