"""Reporting of LLM failures from background code (auto-reply, schedulers), throttled."""
import logging
import time

from src.bot.errors import model_error_text
from src.config import settings
from src.core.notifier import notifier
from src.i18n import get_lang
from src.llm.errors import ModelUnavailableError


logger = logging.getLogger(__name__)

_THROTTLE_SECONDS = 3600
_last_sent: dict[str, float] = {}


async def report_llm_error(exc: Exception) -> None:
    if not isinstance(exc, ModelUnavailableError):
        return
    key = f"{exc.provider}:{exc.model}"
    now = time.monotonic()
    if now - _last_sent.get(key, -_THROTTLE_SECONDS) < _THROTTLE_SECONDS:
        return
    _last_sent[key] = now
    lang = await get_lang(settings.owner_telegram_id)
    await notifier.notify(model_error_text(exc, lang))
