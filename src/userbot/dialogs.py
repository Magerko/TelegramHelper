"""Утилиты для работы с диалогами Telethon."""
import logging

from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User as TgUser

from src.core.chat_service import load_chat
from src.db.models import User
from src.db.repo import upsert_contact
from src.db.session import get_session


logger = logging.getLogger(__name__)


def _entity_kind(entity: object) -> str:
    if isinstance(entity, TgUser):
        return "user"
    if isinstance(entity, Chat):
        return "chat"
    if isinstance(entity, Channel):
        return "channel"
    return "user"


def _entity_display_name(entity: object) -> str:
    if isinstance(entity, TgUser):
        parts = [getattr(entity, "first_name", None), getattr(entity, "last_name", None)]
        name = " ".join(p for p in parts if p).strip()
        if name:
            return name
        return entity.username or str(entity.id)
    title = getattr(entity, "title", None)
    return title or str(getattr(entity, "id", ""))


async def sync_dialogs(client: TelegramClient, owner: User, *, limit: int = 200) -> dict[str, int]:
    stats = {"users": 0, "bots": 0, "chats": 0, "channels": 0, "archived": 0}
    # Paging through iter_dialogs takes network round trips and FloodWait sleeps. Nothing is written
    # meanwhile: an open write transaction would block the mirror ("database is locked").
    found: list[dict] = []
    # archived=True — это отдельная архивная папка, делаем два прохода
    for archived_pass in (False, True):
        async for dialog in client.iter_dialogs(limit=limit, archived=archived_pass):
            entity = dialog.entity
            kind = _entity_kind(entity)
            found.append({
                "peer_id": entity.id,
                "peer_kind": kind,
                "is_bot": bool(getattr(entity, "bot", False)) if isinstance(entity, TgUser) else False,
                "is_archived": bool(getattr(dialog, "archived", archived_pass)),
                "display_name": _entity_display_name(entity),
                "username": getattr(entity, "username", None),
                "phone": getattr(entity, "phone", None),
            })

    async with get_session() as session:  # one short transaction
        for item in found:
            await upsert_contact(session, owner, **item)

    for item in found:
        if item["is_archived"]:
            stats["archived"] += 1
        elif item["peer_kind"] == "user" and item["is_bot"]:
            stats["bots"] += 1
        elif item["peer_kind"] == "user":
            stats["users"] += 1
        elif item["peer_kind"] == "chat":
            stats["chats"] += 1
        else:
            stats["channels"] += 1
    return stats


async def prefetch_recent_messages(
    client: TelegramClient,
    owner_telegram_id: int,
    *,
    top_n: int = 30,
    per_chat: int = 50,
    skip_bots: bool = True,
    skip_channels: bool = False,
) -> dict[str, int]:
    # один разовый прогон при /sync — заполняет БД и FTS5 для холодного старта
    stats = {"chats": 0, "messages": 0, "skipped": 0}
    async for dialog in client.iter_dialogs(limit=top_n * 3, archived=False):
        if stats["chats"] >= top_n:
            break
        entity = dialog.entity
        is_bot = isinstance(entity, TgUser) and bool(getattr(entity, "bot", False))
        if skip_bots and is_bot:
            stats["skipped"] += 1
            continue
        is_channel_only = isinstance(entity, Channel) and getattr(entity, "broadcast", False)
        if skip_channels and is_channel_only:
            stats["skipped"] += 1
            continue
        try:
            msgs = await load_chat(
                client, owner_telegram_id, entity.id,
                limit=per_chat, transcribe=False, parse_docs=False, incremental=True,
            )
            stats["chats"] += 1
            stats["messages"] += len(msgs)
        except Exception:
            logger.exception("prefetch failed for peer %s", entity.id)
            stats["skipped"] += 1
    return stats
