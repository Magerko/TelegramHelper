import openai
from openai import AsyncOpenAI

from src.config import LLM_TIMEOUT_SECONDS, settings
from src.llm.base import ChatMessage
from src.llm.errors import ModelUnavailableError


EMBED_BATCH = 96
# text-embedding-3 accepts ~8k tokens per input; cut well below that
EMBED_MAX_CHARS = 6000


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str) -> None:
        self._client = AsyncOpenAI(api_key=api_key, timeout=LLM_TIMEOUT_SECONDS, max_retries=2)

    async def validate_key(self) -> bool:
        try:
            await self._client.models.list()
            return True
        except Exception:
            return False

    @staticmethod
    def _is_model_error(exc: Exception) -> bool:
        return isinstance(exc, (openai.NotFoundError, openai.PermissionDeniedError)) or (
            isinstance(exc, openai.BadRequestError) and getattr(exc, "code", None) == "model_not_found"
        )

    async def chat(self, messages: list[ChatMessage], *, heavy: bool = False) -> str:
        model = settings.chat_model("openai", heavy)
        try:
            resp = await self._client.chat.completions.create(
                model=model,
                messages=[{"role": m.role, "content": m.content} for m in messages],
            )
        except Exception as exc:
            if self._is_model_error(exc):
                raise ModelUnavailableError("openai", model, settings.chat_model_env("openai", heavy)) from exc
            raise
        return resp.choices[0].message.content or ""

    @property
    def embed_signature(self) -> str:
        return f"openai:{settings.embed_model('openai')}"

    async def embed_many(self, texts: list[str]) -> list[list[float]]:
        model = settings.embed_model("openai")
        out: list[list[float]] = []
        for i in range(0, len(texts), EMBED_BATCH):
            chunk = [t[:EMBED_MAX_CHARS] for t in texts[i:i + EMBED_BATCH]]
            try:
                resp = await self._client.embeddings.create(model=model, input=chunk)
            except Exception as exc:
                if self._is_model_error(exc):
                    raise ModelUnavailableError("openai", model, "OPENAI_EMBED") from exc
                raise
            out.extend(d.embedding for d in sorted(resp.data, key=lambda d: d.index))
        return out

    async def embed(self, text: str) -> list[float]:
        return (await self.embed_many([text]))[0]
