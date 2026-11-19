import asyncio

from google import genai
from google.genai import types as genai_types
from google.genai import errors as genai_errors

from src.config import LLM_TIMEOUT_SECONDS, settings
from src.llm.base import ChatMessage
from src.llm.errors import ModelUnavailableError


EMBED_BATCH = 90  # the API caps a batch at 100 inputs
EMBED_MAX_CHARS = 6000


def _to_gemini_contents(messages: list[ChatMessage]) -> tuple[str | None, list[dict]]:
    """Возвращает (system_instruction, contents) для google-genai."""
    system_chunks: list[str] = []
    contents: list[dict] = []
    for m in messages:
        if m.role == "system":
            system_chunks.append(m.content)
        else:
            role = "model" if m.role == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m.content}]})
    system = "\n\n".join(system_chunks) if system_chunks else None
    return system, contents


def _is_model_error(exc: Exception) -> bool:
    return isinstance(exc, genai_errors.ClientError) and getattr(exc, "code", None) in (403, 404)


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str) -> None:
        self._client = genai.Client(
            api_key=api_key,
            http_options=genai_types.HttpOptions(timeout=LLM_TIMEOUT_SECONDS * 1000),  # milliseconds
        )

    async def validate_key(self) -> bool:
        def _check() -> bool:
            try:
                # пагинированный итератор; первый элемент достаточен
                next(iter(self._client.models.list()))
                return True
            except Exception:
                return False

        return await asyncio.to_thread(_check)

    async def chat(self, messages: list[ChatMessage], *, heavy: bool = False) -> str:
        model = settings.chat_model("gemini", heavy)
        system, contents = _to_gemini_contents(messages)

        def _call() -> str:
            config = {"system_instruction": system} if system else None
            resp = self._client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            return resp.text or ""

        try:
            return await asyncio.to_thread(_call)
        except Exception as exc:
            if _is_model_error(exc):
                raise ModelUnavailableError("gemini", model, settings.chat_model_env("gemini", heavy)) from exc
            raise

    @property
    def embed_signature(self) -> str:
        return f"gemini:{settings.embed_model('gemini')}:{settings.gemini_embed_dim}"

    async def embed_many(self, texts: list[str]) -> list[list[float]]:
        model = settings.embed_model("gemini")
        config = genai_types.EmbedContentConfig(output_dimensionality=settings.gemini_embed_dim)

        def _batch(chunk: list[str]) -> list[list[float]]:
            resp = self._client.models.embed_content(model=model, contents=chunk, config=config)
            vectors = [list(e.values) for e in resp.embeddings]
            if len(vectors) != len(chunk):
                # some models fold a list of strings into one aggregated embedding; ask one by one then
                vectors = [
                    list(self._client.models.embed_content(model=model, contents=t, config=config).embeddings[0].values)
                    for t in chunk
                ]
            return vectors

        out: list[list[float]] = []
        for i in range(0, len(texts), EMBED_BATCH):
            chunk = [t[:EMBED_MAX_CHARS] for t in texts[i:i + EMBED_BATCH]]
            try:
                out.extend(await asyncio.to_thread(_batch, chunk))
            except Exception as exc:
                if _is_model_error(exc):
                    raise ModelUnavailableError("gemini", model, "GEMINI_EMBED") from exc
                raise
        return out

    async def embed(self, text: str) -> list[float]:
        return (await self.embed_many([text]))[0]
