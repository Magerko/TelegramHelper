import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.core.timeutil import fmt_local
from src.db.repo import (
    get_or_create_user,
    list_open_commitments,
    update_commitment_status,
)
from src.db.session import get_session
from src.i18n import t


router = Router(name="todos")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


def _format(c, tz_name: str, lang: str) -> str:
    who = t("todos.who_me", lang) if c.direction == "mine" else (c.peer_name or t("todos.who_them", lang))
    deadline = fmt_local(c.deadline_at, tz_name)
    return t("todos.line", lang, who=html.escape(who), text=html.escape(c.text), deadline=deadline)


def _kb(commitment_id: int, lang: str):
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("todos.btn.done", lang), callback_data=f"todo:done:{commitment_id}"),
        InlineKeyboardButton(text=t("todos.btn.cancel", lang), callback_data=f"todo:cancel:{commitment_id}"),
    )
    return kb.as_markup()


@router.message(Command("todos"))
async def cmd_todos(message: Message, lang: str) -> None:
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        items = await list_open_commitments(session, owner)
        tz_name = owner.settings.timezone

    if not items:
        await message.answer(t("todos.none", lang))
        return

    await message.answer(t("todos.count", lang, n=len(items)))
    for c in items[:30]:
        await message.answer(_format(c, tz_name, lang), reply_markup=_kb(c.id, lang))


@router.callback_query(F.data.startswith("todo:done:"))
async def cb_done(callback: CallbackQuery, lang: str) -> None:
    cid = int(callback.data.split(":")[2])
    async with get_session() as session:
        await update_commitment_status(session, cid, "done")
    if callback.message:
        await callback.message.edit_text(callback.message.html_text + t("todos.marked_done", lang))
    await callback.answer()


@router.callback_query(F.data.startswith("todo:cancel:"))
async def cb_cancel(callback: CallbackQuery, lang: str) -> None:
    cid = int(callback.data.split(":")[2])
    async with get_session() as session:
        await update_commitment_status(session, cid, "cancelled")
    if callback.message:
        await callback.message.edit_text(callback.message.html_text + t("todos.marked_cancelled", lang))
    await callback.answer()
