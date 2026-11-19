"""/news_topics — управление темами для утренних авто-новостей."""
import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.bot.states import NewsTopicStates
from src.core.timeutil import tz_short
from src.db.repo import (
    add_news_topic,
    delete_news_topic,
    get_or_create_user,
    list_news_topics,
    toggle_news_topic,
)
from src.db.session import get_session
from src.i18n import t


router = Router(name="news_topics")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


def _check(value: bool) -> str:
    return "✅" if value else "▫"


async def _render(telegram_id: int, lang: str) -> tuple[str, InlineKeyboardMarkup]:
    async with get_session() as session:
        owner = await get_or_create_user(session, telegram_id)
        topics = await list_news_topics(session, owner)
        s = owner.settings

    if not topics:
        body = t("topics.empty", lang)
    else:
        body = "\n".join(
            t("topics.line", lang, mark=_check(tp.enabled), topic=html.escape(tp.topic), hours=tp.hours)
            for tp in topics
        )
    text = t(
        "topics.title", lang,
        status=t("common.on" if s.news_enabled else "common.off", lang),
        time=s.news_digest_time, tz=tz_short(s.timezone), body=body,
    )

    kb = InlineKeyboardBuilder()
    for tp in topics:
        kb.row(
            InlineKeyboardButton(
                text=f"{_check(tp.enabled)} {tp.topic[:40]}",
                callback_data=f"nt:tog:{tp.id}",
            ),
            InlineKeyboardButton(text="🗑", callback_data=f"nt:del:{tp.id}"),
        )
    kb.row(InlineKeyboardButton(text=t("topics.btn.add", lang), callback_data="nt:add"))
    return text, kb.as_markup()


@router.message(Command("news_topics"))
async def cmd_news_topics(message: Message, lang: str) -> None:
    text, kb = await _render(message.from_user.id, lang)
    await message.answer(text, reply_markup=kb)


async def _refresh(callback: CallbackQuery, lang: str) -> None:
    text, kb = await _render(callback.from_user.id, lang)
    if callback.message:
        try:
            await callback.message.edit_text(text, reply_markup=kb)
        except Exception:
            pass


@router.callback_query(F.data == "nt:add")
async def cb_add(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(NewsTopicStates.waiting_topic)
    await callback.message.answer(t("topics.ask", lang))
    await callback.answer()


@router.message(NewsTopicStates.waiting_topic)
async def step_topic(message: Message, state: FSMContext, lang: str) -> None:
    raw = (message.text or "").strip()
    if not raw:
        await message.answer(t("topics.empty_input", lang))
        return
    parts = raw.rsplit(" ", 1)
    hours = 24
    topic = raw
    if len(parts) == 2 and parts[1].isdigit():
        hours = max(1, min(168, int(parts[1])))
        topic = parts[0].strip()
    if not topic:
        await message.answer(t("topics.bad_input", lang))
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        await add_news_topic(session, owner, topic, hours=hours)

    await state.clear()
    text, kb = await _render(message.from_user.id, lang)
    await message.answer(t("topics.added", lang, topic=html.escape(topic), hours=hours))
    await message.answer(text, reply_markup=kb)


@router.callback_query(F.data.startswith("nt:tog:"))
async def cb_toggle(callback: CallbackQuery, lang: str) -> None:
    topic_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        new_state = await toggle_news_topic(session, owner, topic_id)
    if new_state is None:
        await callback.answer(t("topics.not_found", lang), show_alert=True)
        return
    await _refresh(callback, lang)
    await callback.answer(t("news.on" if new_state else "news.off", lang))


@router.callback_query(F.data.startswith("nt:del:"))
async def cb_delete(callback: CallbackQuery, lang: str) -> None:
    topic_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        ok = await delete_news_topic(session, owner, topic_id)
    if not ok:
        await callback.answer(t("topics.not_found_short", lang), show_alert=True)
        return
    await _refresh(callback, lang)
    await callback.answer(t("topics.deleted", lang))
