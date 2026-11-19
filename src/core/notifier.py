import html
import logging
import re
from typing import TYPE_CHECKING

from src.config import settings


if TYPE_CHECKING:
    from aiogram import Bot


logger = logging.getLogger(__name__)

_TAG = re.compile(r"<[^>]+>")


def _to_plain(text: str) -> str:
    return html.unescape(_TAG.sub("", text))


class Notifier:
    # шлёт сообщения владельцу через control bot — используется userbot-кодом

    def __init__(self) -> None:
        self._bot: "Bot | None" = None

    def attach(self, bot: "Bot") -> None:
        self._bot = bot

    async def notify(self, text: str, *, parse_mode: str | None = "HTML") -> None:
        if self._bot is None:
            # the text itself is never logged: it may be somebody else's private message
            logger.warning("Notifier not attached, dropping a message of %d characters", len(text))
            return
        try:
            await self._bot.send_message(
                chat_id=settings.owner_telegram_id, text=text, parse_mode=parse_mode,
            )
            return
        except Exception as exc:
            if parse_mode is None:
                logger.error("Failed to notify owner: %s", type(exc).__name__)
                return
            logger.warning("Notification rejected (%s); resending as plain text", type(exc).__name__)
        try:
            await self._bot.send_message(
                chat_id=settings.owner_telegram_id, text=_to_plain(text), parse_mode=None,
            )
        except Exception as exc:
            logger.error("Failed to notify owner: %s", type(exc).__name__)


notifier = Notifier()
