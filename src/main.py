import asyncio
import logging

from src import __version__
from src.bot.app import create_bot, run_bot
from src.core.auto_sync import auto_sync_loop
from src.core.digest import digest_scheduler_loop
from src.core.news import news_scheduler_loop
from src.core.reminders import reminders_loop
from src.core.supervisor import supervise
from src.core.vector_store import vector_store
from src.config import settings
from src.crypto import EncryptionKeyError, ensure_key
from src.data_access import DataDirError, ensure_writable
from src.db.session import init_db
from src.userbot.manager import UserbotManager


logger = logging.getLogger(__name__)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )
    logger.info("Starting TelegramAssistant v%s", __version__)

    # before the key and the database: both write into this directory
    try:
        ensure_writable(settings.data_dir)
    except (DataDirError, OSError) as exc:
        logger.error("%s", exc)
        raise SystemExit(1) from None

    try:
        ensure_key()
    except EncryptionKeyError as exc:
        logger.error("%s", exc)
        raise SystemExit(1) from None

    await init_db()
    await vector_store.ensure_schema()

    bot = create_bot()  # the notifier must be attached before any userbot handler can fire
    userbot_manager = UserbotManager()
    await userbot_manager.restore_all()

    loops = {
        "digest-scheduler": digest_scheduler_loop,
        "reminders-loop": reminders_loop,
        "news-scheduler": news_scheduler_loop,
        "auto-sync": auto_sync_loop,
    }
    bg_tasks = [
        asyncio.create_task(supervise(name, factory), name=name) for name, factory in loops.items()
    ]

    try:
        await run_bot(userbot_manager, bot)
    finally:
        for t in bg_tasks:
            t.cancel()
        for t in bg_tasks:
            try:
                await t
            except (asyncio.CancelledError, Exception):
                pass


def run() -> None:
    # SystemExit is not caught: a refusal to start (no encryption key) must leave a non-zero exit code,
    # otherwise `restart: unless-stopped` treats it as a clean stop
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutdown requested")


if __name__ == "__main__":
    run()
