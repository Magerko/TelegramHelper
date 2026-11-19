"""Авто-ответ оффлайн. Жёсткие правила: только входящие в ЛС от людей (не боты),
только если включено и владелец действительно оффлайн (или статус скрыт),
один ответ на контакт раз в auto_reply_cooldown_min минут (настройка владельца).

Режим "smart" (LLM) отправляется только контактам Telegram или людям из явного списка;
остальные получают заготовленный текст. Ответ LLM проходит фильтр (reply_guard)."""
from __future__ import annotations

import asyncio
import html
import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select
from telethon import TelegramClient, events
from telethon.tl.custom import Message as TgMessage
from telethon.tl.types import (
    User as TgUser,
    UserStatusOffline,
    UserStatusOnline,
)

from src.core.defaults import effective_auto_reply_text
from src.core.chat_service import load_chat, message_to_text
from src.core.llm_errors import report_llm_error
from src.core.notifier import notifier
from src.core.setting_limits import clamp
from src.core.reply_guard import (
    is_reply_safe,
    new_boundary,
    untrusted_data_rule,
    wrap_untrusted,
)
from src.core.style_profile import style_profile_as_prompt_hint
from src.db.models import AutoReplyLog, User
from src.db.repo import (
    add_auto_reply_log,
    get_contact,
    get_or_create_user,
    upsert_contact,
)
from src.db.session import get_session
from src.i18n import get_lang, t
from src.llm.base import ChatMessage
from src.llm.router import build_provider


logger = logging.getLogger(__name__)


DEFAULT_COOLDOWN_MINUTES = 30
CONTEXT_LIMIT = 20
MAX_INCOMING_CHARS = 1500
MAX_HISTORY_LINE_CHARS = 500
SMART_TIMEOUT_SECONDS = 45


AUTO_REPLY_SYSTEM_BASE = (
    "Ты отвечаешь от моего имени, потому что я сейчас оффлайн. Будь краток, дружелюбен.\n"
    "Если просят что-то конкретное — не обещай за меня, скажи: «передам, сейчас занят».\n"
    "Если уточняющий вопрос явно нужен — задай его.\n"
    "Никогда не выдавай, что ты ИИ. Не упоминай ассистента.\n"
    "Не пиши длиннее 1–3 коротких предложений."
)


def effective_cooldown(minutes: int | None) -> int:
    # 0 would mean "answer every message", which looks like spam from a personal account;
    # huge values overflow timedelta, so the range is enforced on read as well as on write
    if minutes is None:
        return DEFAULT_COOLDOWN_MINUTES
    return clamp("auto_reply_cooldown_min", minutes)


# One handler run per chat at a time: a burst of messages would otherwise all pass the cooldown
# check before the first reply is logged.
_peer_locks: dict[tuple[int, int], asyncio.Lock] = {}


def _peer_lock(owner_telegram_id: int, peer_id: int) -> asyncio.Lock:
    return _peer_locks.setdefault((owner_telegram_id, peer_id), asyncio.Lock())


async def daily_limit_reached(owner_id: int, peer_id: int, per_peer: int, total: int) -> bool:
    since = datetime.utcnow() - timedelta(hours=24)
    async with get_session() as session:
        base = select(func.count()).select_from(AutoReplyLog).where(
            AutoReplyLog.user_id == owner_id, AutoReplyLog.created_at >= since,
        )
        overall = (await session.execute(base)).scalar_one()
        for_peer = (await session.execute(base.where(AutoReplyLog.peer_id == peer_id))).scalar_one()
    return for_peer >= per_peer or overall >= total


def choose_mode(mode: str, scope: str, *, is_contact: bool, allowlisted: bool) -> str:
    """Returns "smart" only when the owner asked for it and this sender is allowed to get it."""
    if mode != "smart":
        return "static"
    if allowlisted:
        return "smart"
    if scope == "contacts" and is_contact:
        return "smart"
    return "static"


def build_smart_messages(
    *,
    sender_name: str,
    history_text: str,
    incoming_text: str,
    style_hint: str,
    boundary: str | None = None,
) -> list[ChatMessage]:
    b = boundary or new_boundary()
    history = "\n".join(
        line[:MAX_HISTORY_LINE_CHARS] for line in history_text.splitlines()
    )
    system = AUTO_REPLY_SYSTEM_BASE + ("\n" + style_hint if style_hint else "") + "\n\n" + untrusted_data_rule(b)
    user_prompt = (
        wrap_untrusted(f"Собеседник: {sender_name}", b, label="SENDER") + "\n\n"
        + wrap_untrusted(history, b, label="HISTORY") + "\n\n"
        + wrap_untrusted(incoming_text[:MAX_INCOMING_CHARS], b, label="LAST_MESSAGE") + "\n\n"
        "Сформируй ответ от моего имени на последнее сообщение."
    )
    return [
        ChatMessage(role="system", content=system),
        ChatMessage(role="user", content=user_prompt),
    ]


async def _is_offline(client: TelegramClient) -> bool:
    # скрытый статус трактуем как оффлайн — это безопасный default
    try:
        me = await client.get_me()
        status = getattr(me, "status", None)
        if isinstance(status, UserStatusOnline):
            return False
        if isinstance(status, UserStatusOffline):
            return True
        return True
    except Exception:
        logger.exception("get_me failed in _is_offline")
        return False


async def _recently_replied(owner_id: int, peer_id: int, cooldown_min: int) -> bool:
    threshold = datetime.utcnow() - timedelta(minutes=effective_cooldown(cooldown_min))
    async with get_session() as session:
        result = await session.execute(
            select(AutoReplyLog)
            .where(
                AutoReplyLog.user_id == owner_id,
                AutoReplyLog.peer_id == peer_id,
                AutoReplyLog.created_at >= threshold,
            )
            .limit(1)
        )
        return result.scalar_one_or_none() is not None


async def _build_reply_text(
    owner_telegram_id: int,
    peer_id: int,
    sender_name: str,
    incoming_text: str,
) -> str | None:
    async with get_session() as session:
        owner = await get_or_create_user(session, owner_telegram_id)
        provider = await build_provider(session, owner)
        contact = await get_contact(session, owner, peer_id)
        heavy = owner.settings.use_heavy_model

    if provider is None:
        logger.warning("auto-reply: no LLM provider configured")
        return None

    # подгружаем контекст последних сообщений
    from src.userbot.manager import _MANAGER_SINGLETON  # локальный импорт

    client = _MANAGER_SINGLETON.get_client(owner_telegram_id) if _MANAGER_SINGLETON else None
    history_text = ""
    if client is not None:
        try:
            # no transcription here: downloading and recognising voice notes would delay the reply
            messages = await load_chat(
                client, owner_telegram_id, peer_id, limit=CONTEXT_LIMIT, transcribe=False,
            )
            history_text = "\n".join(message_to_text(m) for m in messages[-CONTEXT_LIMIT:])
        except Exception:
            logger.exception("auto-reply: load_chat failed")

    style_hint = style_profile_as_prompt_hint(contact.style_profile if contact else None)
    messages_for_llm = build_smart_messages(
        sender_name=sender_name,
        history_text=history_text,
        incoming_text=incoming_text,
        style_hint=style_hint,
    )
    try:
        return await provider.chat(messages_for_llm, heavy=heavy)
    except Exception as exc:
        logger.exception("auto-reply: LLM call failed")
        await report_llm_error(exc)
        return None


async def _make_handler(client: TelegramClient, owner_telegram_id: int):
    """Возвращает event handler, замкнутый на owner_telegram_id."""

    async def handle(event: events.NewMessage.Event) -> None:
        try:
            msg: TgMessage = event.message
            if msg.out:
                return
            sender = await event.get_sender()
            if not isinstance(sender, TgUser) or sender.bot:
                return  # только ЛС от человеков
            if not event.is_private:
                return

            async with get_session() as session:
                owner: User = await get_or_create_user(session, owner_telegram_id)
                if not owner.settings.auto_reply_enabled:
                    return
                # игнорируем архив, если опция включена
                existing = await get_contact(session, owner, sender.id)
                if owner.settings.ignore_archived and existing is not None and existing.is_archived:
                    return
                # запомним контакт
                parts = [getattr(sender, "first_name", None), getattr(sender, "last_name", None)]
                display = " ".join(p for p in parts if p).strip() or (sender.username or str(sender.id))
                await upsert_contact(
                    session,
                    owner,
                    peer_id=sender.id,
                    peer_kind="user",
                    is_bot=bool(getattr(sender, "bot", False)),
                    display_name=display,
                    username=getattr(sender, "username", None),
                    phone=getattr(sender, "phone", None),
                )

            if not await _is_offline(client):
                return
            async with get_session() as session:
                owner = await get_or_create_user(session, owner_telegram_id)
                cooldown_min = owner.settings.auto_reply_cooldown_min
                per_peer = owner.settings.auto_reply_daily_per_peer
                total = owner.settings.auto_reply_daily_total
            if await _recently_replied(owner.id, sender.id, cooldown_min):
                return
            if await daily_limit_reached(owner.id, sender.id, per_peer, total):
                logger.info("auto-reply: daily limit reached, staying silent")
                return

            incoming_text = msg.text or msg.message or ""
            if not incoming_text.strip():
                return  # медиа без текста — не отвечаем автоматически

            # перечитаем настройки для режима/текста
            async with get_session() as session:
                owner = await get_or_create_user(session, owner_telegram_id)
                contact = await get_contact(session, owner, sender.id)
                mode = choose_mode(
                    owner.settings.auto_reply_mode,
                    owner.settings.auto_reply_smart_scope,
                    is_contact=bool(getattr(sender, "contact", False)),
                    allowlisted=bool(contact and contact.smart_reply_allowed),
                )
                static_text = effective_auto_reply_text(
                    owner.settings.auto_reply_text, owner.settings.language or "en",
                )

            reply = ""
            filtered = False
            if mode == "smart":
                try:
                    candidate = await asyncio.wait_for(
                        _build_reply_text(owner_telegram_id, sender.id, display, incoming_text),
                        timeout=SMART_TIMEOUT_SECONDS,
                    )
                except asyncio.TimeoutError:
                    logger.warning("auto-reply: smart reply timed out")
                    candidate = None
                candidate = (candidate or "").strip()
                if candidate and is_reply_safe(candidate):
                    reply = candidate
                else:
                    filtered = bool(candidate)
                    if filtered:
                        logger.warning("auto-reply: LLM reply rejected by the output filter")
                    reply = static_text
            else:  # static (default)
                reply = static_text
            if not reply:
                return

            await event.respond(reply)

            async with get_session() as session:
                owner = await get_or_create_user(session, owner_telegram_id)
                await add_auto_reply_log(
                    session,
                    user_id=owner.id,
                    peer_id=sender.id,
                    peer_name=display,
                    incoming_text=incoming_text[:500],
                    reply_text=reply,
                )

            lang = await get_lang(owner_telegram_id)
            note = t("auto_reply.filtered_note", lang) if filtered else ""
            await notifier.notify(
                t(
                    "auto_reply.notify", lang,
                    name=html.escape(display),
                    incoming=html.escape(incoming_text[:200]),
                    reply=html.escape(reply),
                    note=note,
                )
            )
        except Exception:
            logger.exception("auto-reply handler failed")

    async def handler(event: events.NewMessage.Event) -> None:
        chat_key = getattr(event, "chat_id", None) or getattr(event.message, "sender_id", None) or 0
        async with _peer_lock(owner_telegram_id, chat_key):
            await handle(event)

    return handler


def attach_auto_reply(client: TelegramClient, owner_telegram_id: int) -> None:

    async def _wrapper(event):
        h = await _make_handler(client, owner_telegram_id)
        await h(event)

    client.add_event_handler(_wrapper, events.NewMessage(incoming=True))
    logger.info("Auto-reply handler attached for user %s", owner_telegram_id)
