import asyncio
import logging
from pathlib import Path

from src.config import LOCAL_TRANSCRIBE_TIMEOUT_SECONDS, WHISPER_API_TIMEOUT_SECONDS
from src.db.repo import cache_transcript, get_cached_transcript
from src.db.session import get_session


logger = logging.getLogger(__name__)


class TranscriptionUnavailable(Exception):
    """The service as a whole cannot work now (no key, no model, network, API refuses): not the file's fault."""


class TranscriptionService:
    """Локальный faster-whisper / OpenAI Whisper API / hybrid (local с fallback в API)."""

    def __init__(self, model_size: str = "small") -> None:
        self._model_size = model_size
        self._model = None
        self._lock = asyncio.Lock()

    async def _ensure_local_model(self) -> object:
        if self._model is not None:
            return self._model
        async with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel  # тяжёлый импорт держим ленивым

                def _load() -> object:
                    return WhisperModel(self._model_size, device="auto", compute_type="auto")

                try:
                    self._model = await asyncio.to_thread(_load)
                except Exception as exc:
                    raise TranscriptionUnavailable(f"local model is not available: {exc}") from exc
        return self._model

    async def _transcribe_local(self, path: Path, language: str | None) -> str:
        model = await self._ensure_local_model()

        def _run() -> str:
            segments, _info = model.transcribe(str(path), language=language)
            return " ".join(seg.text.strip() for seg in segments).strip()

        return await asyncio.wait_for(asyncio.to_thread(_run), timeout=LOCAL_TRANSCRIBE_TIMEOUT_SECONDS)

    async def _transcribe_api(self, path: Path, openai_key: str, language: str | None) -> str:
        import openai

        client = openai.AsyncOpenAI(api_key=openai_key, timeout=WHISPER_API_TIMEOUT_SECONDS, max_retries=1)
        try:
            with path.open("rb") as f:
                resp = await client.audio.transcriptions.create(
                    model="whisper-1",
                    file=f,
                    language=language,
                )
        except (
            openai.APIConnectionError, openai.AuthenticationError, openai.PermissionDeniedError,
            openai.RateLimitError, openai.InternalServerError,
        ) as exc:
            # a 400 (unreadable file) is not in this list: that one is the file's problem
            raise TranscriptionUnavailable(f"OpenAI API: {exc}") from exc
        return resp.text

    async def transcribe(
        self,
        path: Path,
        *,
        file_id: str | None = None,
        mode: str = "hybrid",
        openai_key: str | None = None,
        language: str | None = None,
    ) -> str:
        # file_id используется как ключ кэша — обычно telegram media file_unique_id
        if file_id:
            async with get_session() as session:
                cached = await get_cached_transcript(session, file_id)
                if cached:
                    return cached

        text = ""
        if mode == "api":
            if not openai_key:
                raise TranscriptionUnavailable("OpenAI API key required for transcription mode='api'")
            text = await self._transcribe_api(path, openai_key, language)
        elif mode == "local":
            text = await self._transcribe_local(path, language)
        else:  # hybrid
            try:
                text = await self._transcribe_local(path, language)
            except Exception:
                logger.exception("Local transcription failed, falling back to API")
                if openai_key:
                    text = await self._transcribe_api(path, openai_key, language)
                else:
                    raise

        if file_id and text:
            async with get_session() as session:
                await cache_transcript(session, file_id, text)
        return text


transcription_service = TranscriptionService()
