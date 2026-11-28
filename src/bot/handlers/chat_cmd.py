import asyncio
import html
import json
import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.core.chat_service import load_chat
from src.core.commitment_extractor import extract_and_save_commitments
from src.core.contact_resolver import ContactCandidate, resolve
from src.core.summarizer import catchup, draft_reply, summarize_chat
from src.db.repo import get_contact, get_or_create_user
from src.db.session import get_session
from src.i18n import t
from src.llm.router import build_provider
from src.userbot.manager import UserbotManager


logger = logging.getLogger(__name__)
router = Router(name="chat_cmd")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


def _candidates_keyboard(action: str, candidates: list[ContactCandidate], lang: str) -> InlineKeyboardMarkup:
    """Кнопки выбора контакта. callback_data: chat:<action>:<peer_id>"""
    kb = InlineKeyboardBuilder()
    for c in candidates:
        kb.row(InlineKeyboardButton(
            text=f"{c.label()} · {c.score}",
            callback_data=f"chat:{action}:{c.peer_id}",
        ))
    kb.row(InlineKeyboardButton(text=t("chat.btn.cancel", lang), callback_data="chat:cancel:0"))
    return kb.as_markup()


def _actions_keyboard(peer_id: int, lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("chat.btn.summary", lang), callback_data=f"chat:summary:{peer_id}"),
        InlineKeyboardButton(text=t("chat.btn.tasks", lang), callback_data=f"chat:tasks:{peer_id}"),
    )
    kb.row(
        InlineKeyboardButton(text=t("chat.btn.draft", lang), callback_data=f"chat:draft:{peer_id}"),
        InlineKeyboardButton(text=t("chat.btn.catchup", lang), callback_data=f"chat:catchup:{peer_id}"),
    )
    return kb.as_markup()


async def _ensure_client(message: Message, userbot_manager: UserbotManager, lang: str):
    client = userbot_manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return None
    return client


@router.message(Command("chat"))
async def cmd_chat(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    client = await _ensure_client(message, userbot_manager, lang)
    if client is None:
        return

    query = (command.args or "").strip()
    if not query:
        await message.answer(t("chat.usage", lang))
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)

    candidates = await resolve(client, owner, query)
    if not candidates:
        await message.answer(t("chat.not_found", lang))
        return

    if len(candidates) == 1 or candidates[0].score >= 90:
        await _show_actions(message, candidates[0], lang)
        return

    await message.answer(
        t("chat.which_one", lang),
        reply_markup=_candidates_keyboard("pick", candidates, lang),
    )


async def _show_actions(message: Message, candidate: ContactCandidate, lang: str) -> None:
    await message.answer(
        t("chat.selected", lang, name=html.escape(candidate.label())),
        reply_markup=_actions_keyboard(candidate.peer_id, lang),
    )


@router.callback_query(F.data.startswith("chat:cancel:"))
async def cb_cancel(callback: CallbackQuery, lang: str) -> None:
    if callback.message:
        await callback.message.edit_text(t("chat.cancelled", lang))
    await callback.answer()


@router.callback_query(F.data.startswith("chat:pick:"))
async def cb_pick(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        contact = await get_contact(session, owner, peer_id)
    label = contact.display_name if contact else str(peer_id)
    if callback.message:
        await callback.message.edit_text(
            t("chat.selected", lang, name=html.escape(label)),
            reply_markup=_actions_keyboard(peer_id, lang),
        )
    await callback.answer()


async def _action_load(callback: CallbackQuery, userbot_manager: UserbotManager, peer_id: int, lang: str):
    """Готовит данные для действий: client, owner, contact, messages, provider."""
    client = userbot_manager.get_client(callback.from_user.id)
    if client is None:
        await callback.answer(t("chat.need_login_alert", lang), show_alert=True)
        return None

    await callback.answer(t("chat.loading_alert", lang))
    if callback.message:
        await callback.message.edit_text(t("chat.loading", lang))

    messages = await load_chat(client, callback.from_user.id, peer_id, limit=50, transcribe=True)
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        contact = await get_contact(session, owner, peer_id)
        provider = await build_provider(session, owner)
        heavy = owner.settings.use_heavy_model

    if contact is None:
        if callback.message:
            await callback.message.edit_text(t("chat.contact_missing", lang))
        return None
    if provider is None:
        if callback.message:
            await callback.message.edit_text(t("chat.no_key", lang))
        return None
    return client, owner, contact, messages, provider, heavy


@router.callback_query(F.data.startswith("chat:summary:"))
async def cb_summary(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    bundle = await _action_load(callback, userbot_manager, peer_id, lang)
    if bundle is None:
        return
    _client, _owner, contact, messages, provider, heavy = bundle

    text = await summarize_chat(provider, contact, messages, heavy=heavy, lang=lang)
    if callback.message:
        await callback.message.edit_text(
            t("chat.summary_title", lang, name=html.escape(contact.display_name), body=text),
            reply_markup=_actions_keyboard(peer_id, lang),
        )


@router.callback_query(F.data.startswith("chat:tasks:"))
async def cb_tasks(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    bundle = await _action_load(callback, userbot_manager, peer_id, lang)
    if bundle is None:
        return
    _client, owner, contact, messages, provider, _heavy = bundle

    items = await extract_and_save_commitments(
        provider,
        user_id=owner.id,
        contact=contact,
        messages=messages,
    )

    if not items:
        body = t("chat.no_commitments", lang)
    else:
        lines = []
        for it in items:
            who = t("chat.who_me", lang) if it.get("direction") == "mine" else t("chat.who_them", lang)
            deadline = it.get("deadline")
            tail = t("chat.until", lang, deadline=html.escape(str(deadline))) if deadline else ""
            lines.append(f"• <b>{who}</b>: {html.escape(str(it.get('text', '')))}{tail}")
        body = "\n".join(lines)

    if callback.message:
        await callback.message.edit_text(
            t("chat.tasks_title", lang, name=html.escape(contact.display_name), body=body),
            reply_markup=_actions_keyboard(peer_id, lang),
        )


@router.callback_query(F.data.startswith("chat:draft:"))
async def cb_draft(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    bundle = await _action_load(callback, userbot_manager, peer_id, lang)
    if bundle is None:
        return
    _client, _owner, contact, messages, provider, heavy = bundle

    draft = await draft_reply(provider, contact, messages, heavy=heavy)
    payload = json.dumps({"peer_id": peer_id, "text": draft}, ensure_ascii=False)

    from src.db.repo import action_ref, create_pending_action
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        action = await create_pending_action(
            session, user_id=owner.id, kind="send_message", payload=payload
        )

    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("chat.btn.send", lang), callback_data=f"send:confirm:{action_ref(action)}"),
        InlineKeyboardButton(text=t("chat.btn.cancel", lang), callback_data=f"send:cancel:{action_ref(action)}"),
    )
    if callback.message:
        await callback.message.edit_text(
            t("chat.draft_title", lang, name=html.escape(contact.display_name), draft=html.escape(draft)),
            reply_markup=kb.as_markup(),
        )


@router.callback_query(F.data.startswith("chat:catchup:"))
async def cb_catchup(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    bundle = await _action_load(callback, userbot_manager, peer_id, lang)
    if bundle is None:
        return
    _client, _owner, contact, messages, provider, heavy = bundle

    text = await catchup(provider, contact, messages, heavy=heavy, lang=lang)
    if callback.message:
        await callback.message.edit_text(
            t("chat.catchup_title", lang, name=html.escape(contact.display_name), body=text),
            reply_markup=_actions_keyboard(peer_id, lang),
        )


@router.message(Command("sync"))
async def cmd_sync(message: Message, userbot_manager: UserbotManager, lang: str) -> None:
    """Sync метаданные диалогов + фоновый prefetch последних сообщений."""
    client = await _ensure_client(message, userbot_manager, lang)
    if client is None:
        return
    from src.userbot.dialogs import prefetch_recent_messages, sync_dialogs

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
    stats = await sync_dialogs(client, owner, limit=500)
    total = sum(stats.values())
    await message.answer(t(
        "chat.sync_done", lang, total=total, users=stats["users"], bots=stats["bots"],
        chats=stats["chats"], channels=stats["channels"], archived=stats["archived"],
    ))

    async def _bg_prefetch() -> None:
        try:
            ps = await prefetch_recent_messages(
                client, message.from_user.id, top_n=30, per_chat=50, skip_channels=False,
            )
            await message.answer(t("chat.prefetch_done", lang, chats=ps["chats"], messages=ps["messages"]))
        except Exception:
            logger.exception("prefetch failed")
            await message.answer(t("chat.prefetch_failed", lang))

    asyncio.create_task(_bg_prefetch())
