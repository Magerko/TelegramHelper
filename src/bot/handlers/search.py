import html
import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.core.chat_service import load_chat
from src.core.contact_resolver import resolve
from src.core.indexer import index_chat
from src.core.search_service import hybrid_search
from src.db.repo import get_contact, get_or_create_user
from src.db.session import get_session
from src.i18n import t
from src.llm.router import build_provider
from src.userbot.manager import UserbotManager


logger = logging.getLogger(__name__)
router = Router(name="search")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


def _result_keyboard(peer_id: int, message_id: int, lang: str):
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("search.btn.forward", lang), callback_data=f"search:fwd:{peer_id}:{message_id}"),
    )
    return kb.as_markup()


@router.message(Command("index"))
async def cmd_index(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    client = userbot_manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return
    query = (command.args or "").strip()
    if not query:
        await message.answer(t("search.usage_index", lang))
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
    candidates = await resolve(client, owner, query)
    if not candidates:
        await message.answer(t("search.not_found_contact", lang))
        return
    if len(candidates) > 1 and candidates[0].score < 90:
        kb = InlineKeyboardBuilder()
        for c in candidates:
            kb.row(InlineKeyboardButton(text=f"{c.label()} · {c.score}",
                                        callback_data=f"search:idx:{c.peer_id}"))
        kb.row(InlineKeyboardButton(text=t("search.btn.cancel", lang), callback_data="search:cancel:0"))
        await message.answer(t("search.pick_to_index", lang), reply_markup=kb.as_markup())
        return

    await _do_index(message, candidates[0].peer_id, userbot_manager, lang)


@router.callback_query(F.data.startswith("search:idx:"))
async def cb_idx_pick(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    if callback.message:
        await callback.message.edit_text(t("search.indexing", lang))
    await _do_index(callback.message, peer_id, userbot_manager, lang, telegram_id=callback.from_user.id)
    await callback.answer()


async def _do_index(message_or_msg, peer_id: int, userbot_manager: UserbotManager, lang: str,
                    telegram_id: int | None = None) -> None:
    tg_id = telegram_id or message_or_msg.from_user.id
    client = userbot_manager.get_client(tg_id)
    if client is None:
        await message_or_msg.answer(t("search.no_userbot", lang))
        return

    # сначала подтянуть до 500 сообщений в БД
    await load_chat(client, tg_id, peer_id, limit=500, transcribe=True, parse_docs=True)

    async with get_session() as session:
        owner = await get_or_create_user(session, tg_id)
        contact = await get_contact(session, owner, peer_id)
        provider = await build_provider(session, owner)

    if not contact or not provider:
        await message_or_msg.answer(t("search.no_contact_or_key", lang))
        return

    n = await index_chat(provider, owner, contact)
    await message_or_msg.answer(t("search.indexed", lang, n=n, name=html.escape(contact.display_name)))


@router.callback_query(F.data == "search:cancel:0")
async def cb_cancel(callback: CallbackQuery, lang: str) -> None:
    if callback.message:
        await callback.message.edit_text(t("search.cancelled", lang))
    await callback.answer()


@router.message(Command("search"))
async def cmd_search(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    query = (command.args or "").strip()
    if not query:
        await message.answer(t("search.usage", lang))
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        provider = await build_provider(session, owner)  # None without a key: full-text search still works

    hits = await hybrid_search(owner, provider, query, limit=8)
    if not hits:
        await message.answer(t("search.nothing", lang))
        return

    for hit in hits:
        head = f"<b>{html.escape(hit.peer_name or str(hit.peer_id))}</b>"
        await message.answer(
            f"{head}\n{html.escape(hit.text[:600])}",
            reply_markup=_result_keyboard(hit.peer_id, hit.message_id, lang),
        )


@router.callback_query(F.data.startswith("search:fwd:"))
async def cb_forward(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    parts = callback.data.split(":")
    peer_id = int(parts[2])
    msg_id = int(parts[3])
    client = userbot_manager.get_client(callback.from_user.id)
    if client is None:
        await callback.answer(t("search.forward_no_userbot", lang), show_alert=True)
        return
    try:
        entity = await client.get_entity(peer_id)
        await client.forward_messages("me", msg_id, entity)
    except Exception:
        logger.exception("forward failed")
        await callback.answer(t("search.forward_failed", lang), show_alert=True)
        return
    await callback.answer(t("search.forwarded", lang))
