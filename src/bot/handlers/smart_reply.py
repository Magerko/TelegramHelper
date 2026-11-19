"""/smart_allow и /smart_deny — явный список людей, которым разрешён умный авто-ответ.
Совпадение по имени нечёткое, а разрешение даёт право отвечать от моего имени, поэтому
найденного человека всегда показываем и просим выбрать кнопкой (молча берётся только точное имя)."""
import html

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.core.contact_resolver import resolve
from src.db.repo import get_contact, get_or_create_user
from src.db.session import get_session
from src.i18n import t
from src.userbot.manager import UserbotManager


router = Router(name="smart_reply")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())

EXACT_SCORE = 100
MAX_CHOICES = 3


async def _apply(telegram_id: int, peer_id: int, value: bool) -> str | None:
    """Sets the flag; returns the display name, or None when the contact is unknown."""
    async with get_session() as session:
        owner = await get_or_create_user(session, telegram_id)
        contact = await get_contact(session, owner, peer_id)
        if contact is None:
            return None
        contact.smart_reply_allowed = value
        return contact.display_name


async def _start(message: Message, command: CommandObject, manager: UserbotManager, lang: str, value: bool) -> None:
    client = manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return
    query = (command.args or "").strip()
    if not query:
        await message.answer(t("smart.usage_allow" if value else "smart.usage_deny", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
    candidates = (await resolve(client, owner, query))[:MAX_CHOICES]
    if not candidates:
        await message.answer(t("smart.not_found", lang))
        return

    top = candidates[0]
    if top.score >= EXACT_SCORE and top.display_name.casefold() == query.casefold() and (
        len(candidates) == 1 or candidates[1].score < EXACT_SCORE
    ):
        name = await _apply(message.from_user.id, top.peer_id, value)
        if name is None:
            await message.answer(t("smart.not_found", lang))
            return
        await message.answer(t("smart.allowed" if value else "smart.denied", lang, name=html.escape(top.label())))
        return

    flag = 1 if value else 0
    kb = InlineKeyboardBuilder()
    for c in candidates:
        kb.row(InlineKeyboardButton(text=f"{c.label()} · {c.score}", callback_data=f"smart:set:{flag}:{c.peer_id}"))
    kb.row(InlineKeyboardButton(text=t("chat.btn.cancel", lang), callback_data="smart:cancel"))
    await message.answer(
        t("smart.confirm_allow" if value else "smart.confirm_deny", lang, name=html.escape(top.label())),
        reply_markup=kb.as_markup(),
    )


@router.message(Command("smart_allow"))
async def cmd_smart_allow(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    await _start(message, command, userbot_manager, lang, True)


@router.message(Command("smart_deny"))
async def cmd_smart_deny(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    await _start(message, command, userbot_manager, lang, False)


@router.callback_query(F.data.startswith("smart:set:"))
async def cb_set(callback: CallbackQuery, lang: str) -> None:
    _, _, flag, peer = callback.data.split(":")
    value = flag == "1"
    name = await _apply(callback.from_user.id, int(peer), value)
    if callback.message:
        if name is None:
            await callback.message.edit_text(t("smart.not_found", lang))
        else:
            await callback.message.edit_text(t("smart.allowed" if value else "smart.denied", lang, name=html.escape(name)))
    await callback.answer()


@router.callback_query(F.data == "smart:cancel")
async def cb_cancel(callback: CallbackQuery, lang: str) -> None:
    if callback.message:
        await callback.message.edit_text(t("common.cancelled", lang))
    await callback.answer()
