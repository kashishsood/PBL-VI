"""
Groq LLM client with streaming support.
Free API key: https://console.groq.com (no credit card required)
"""
from typing import AsyncGenerator, Optional

from groq import AsyncGroq
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings


class GroqClient:
    """
    Async client for Groq's ultra-fast inference API.
    Supports streaming and non-streaming generation.
    """

    def __init__(self) -> None:
        if not settings.GROQ_API_KEY:
            logger.warning("GROQ_API_KEY not set — LLM calls will fail")
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL

    # ── Non-streaming generation ──────────────────────────────────────────────

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate(self, prompt: str, system: Optional[str] = None) -> str:
        """
        Generate a complete response (non-streaming).
        Used for structured outputs like JSON extraction.
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
        return response.choices[0].message.content or ""

    # ── Streaming generation ──────────────────────────────────────────────────

    async def stream(
        self, prompt: str, system: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream tokens from Groq one by one.
        Yields individual token strings.
        """
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
            stream=True,
        )

        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content

    # ── Health check ──────────────────────────────────────────────────────────

    async def health_check(self) -> bool:
        """Return True if Groq API is reachable."""
        try:
            await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
            )
            return True
        except Exception as e:
            logger.warning(f"Groq health check failed: {e}")
            return False


# Module-level singleton
groq_client = GroqClient()
