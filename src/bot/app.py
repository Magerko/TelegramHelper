import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from src.bot.commands import register_commands
from src.bot.errors import router as errors_router
from src.bot.setting_confirm import router as setting_confirm_router
from src.bot.middleware import ForwardedCommandMiddleware, LanguageMiddleware
from src.bot.handlers import (
    catchup_cmd,
    chat_cmd,
    digest_cmd,
    free_text,
    login,
    news_cmd,
    news_topics,
    search,
    send,
    settings as settings_handlers,
    smart_reply,
    start,
    style_cmd,
    todos,
)
from src.config import settings
from src.core.notifier import notifier
from src.userbot.manager import UserbotManager


logger = logging.getLogger(__name__)


def create_bot() -> Bot:
    """Created before the userbots are restored, so that their handlers can reach the owner from the start."""
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    notifier.attach(bot)
    return bot


def build_dispatcher(userbot_manager: UserbotManager) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    dp["userbot_manager"] = userbot_manager
    dp.message.outer_middleware(LanguageMiddleware())
    dp.message.outer_middleware(ForwardedCommandMiddleware())  # after LanguageMiddleware: needs `lang`
    dp.callback_query.outer_middleware(LanguageMiddleware())

    dp.include_router(errors_router)
    dp.include_router(setting_confirm_router)
    dp.include_router(start.router)
    dp.include_router(login.router)
    dp.include_router(settings_handlers.router)
    dp.include_router(chat_cmd.router)
    dp.include_router(catchup_cmd.router)
    dp.include_router(send.router)
    dp.include_router(smart_reply.router)
    dp.include_router(search.router)
    dp.include_router(todos.router)
    dp.include_router(digest_cmd.router)
    dp.include_router(style_cmd.router)
    dp.include_router(news_cmd.router)
    dp.include_router(news_topics.router)
    # ВАЖНО: free_text — самым последним, чтобы команды и FSM перехватили текст раньше
    dp.include_router(free_text.router)
    return dp


async def run_bot(userbot_manager: UserbotManager, bot: Bot | None = None) -> None:
    bot = bot or create_bot()
    dp = build_dispatcher(userbot_manager)

    me = await bot.get_me()
    logger.info("Control bot started as @%s", me.username)

    try:
        await register_commands(bot)
    except Exception:
        logger.exception("set_my_commands failed")

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
