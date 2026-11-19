import logging

from aiogram import Router
from aiogram.types import ErrorEvent

from src.config import settings
from src.i18n import get_lang, t
from src.crypto import DecryptionError
from src.llm.errors import ModelUnavailableError


logger = logging.getLogger(__name__)
router = Router(name="errors")


def model_error_text(exc: ModelUnavailableError, lang: str) -> str:
    return t("error.model_unavailable", lang, model=exc.model, provider=exc.provider, env_var=exc.env_var)


@router.errors()
async def on_error(event: ErrorEvent) -> bool:
    exc = event.exception
    update = event.update
    target = None
    if update.message is not None:
        target = update.message
    elif update.callback_query is not None:
        target = update.callback_query.message
        try:
            await update.callback_query.answer()
        except Exception:
            pass
    if isinstance(exc, ModelUnavailableError):
        logger.warning("model unavailable: %s", exc)
    else:
        logger.exception("unhandled error in update handler", exc_info=exc)
    if target is not None:
        try:
            lang = await get_lang(settings.owner_telegram_id)
            if isinstance(exc, ModelUnavailableError):
                text = model_error_text(exc, lang)
            elif isinstance(exc, DecryptionError):
                text = t("key.cannot_decrypt", lang)
            else:
                text = t("error.generic", lang)
            await target.answer(text)
        except Exception:
            logger.exception("could not deliver the error message")
    return True
