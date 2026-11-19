from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from src.config import settings
from src.i18n import pick_language, resolve_lang


class LanguageMiddleware(BaseMiddleware):
    """Puts the owner's interface language into handler kwargs as `lang`."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is not None and user.id == settings.owner_telegram_id:
            data["lang"] = await resolve_lang(user.id, user.language_code)
        else:
            # strangers never touch the database; the filters drop their updates anyway
            data["lang"] = pick_language(getattr(user, "language_code", None))
        return await handler(event, data)
