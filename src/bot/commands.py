from aiogram import Bot
from aiogram.types import BotCommand

from src.i18n import SUPPORTED, t


COMMANDS = (
    "start", "help", "login", "logout", "cancel", "sync", "settings", "chat", "catchup", "send",
    "search", "index", "todos", "digest", "style", "news", "news_channels", "news_topics",
    "smart_allow", "smart_deny",
)


def commands_for(lang: str) -> list[BotCommand]:
    return [BotCommand(command=c, description=t(f"cmd.{c}", lang)) for c in COMMANDS]


async def register_commands(bot: Bot) -> None:
    """Fills the "/" menu: English as the default, plus a localized list per supported language."""
    await bot.set_my_commands(commands_for("en"))
    for lang in SUPPORTED:
        await bot.set_my_commands(commands_for(lang), language_code=lang)
