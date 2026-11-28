from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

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


def forwarded_command_text(message: Message) -> str | None:
    """Text of a forwarded message that would otherwise be taken for a bot command, else None."""
    if getattr(message, "forward_origin", None) is None:
        return None
    text = message.text or message.caption or ""
    # aiogram's Command filter splits on whitespace, so "  /logout" is a command too
    return text if text.lstrip().startswith("/") else None


class ForwardedCommandMiddleware(BaseMiddleware):
    """A forwarded "/logout" was written by somebody else and is not the owner's command. On the
    dispatcher it is caught before any router (commands, FSM steps) can see it and is retold, like
    any other forwarded text."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        text = forwarded_command_text(event) if isinstance(event, Message) else None
        if text is None:
            return await handler(event, data)
        user = data.get("event_from_user")
        if user is None or user.id != settings.owner_telegram_id:
            return None
        from src.bot.handlers.free_text import _summarize_forwarded  # the handlers import this module

        lang = data.get("lang") or pick_language(getattr(user, "language_code", None))
        await _summarize_forwarded(text.strip(), event, lang)
        return None
