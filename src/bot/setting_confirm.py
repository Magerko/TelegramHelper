"""Confirmation of sensitive settings. A change requested by the LLM agent (that is, by whatever text
reached it) is only applied after the owner presses a button, like sending a message."""
from __future__ import annotations

import html
import json
import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.core.reply_guard import contains_risky_content
from src.db.repo import (
    create_pending_action,
    delete_pending_action,
    get_or_create_user,
    get_pending_action,
)
from src.db.session import get_session
from src.i18n import t


logger = logging.getLogger(__name__)
router = Router(name="setting_confirm")
router.callback_query.filter(OwnerOnly())

# Whoever controls these controls what is sent in the owner's name, where the data goes and what is hidden.
CONFIRM_KEYS = frozenset({
    "auto_reply_enabled", "auto_reply_mode", "auto_reply_text", "auto_reply_smart_scope",
    "auto_reply_cooldown_min", "auto_reply_daily_per_peer", "auto_reply_daily_total",
    "llm_provider", "transcription_mode", "ignore_archived",
})

_KIND = "set_setting"
_SHOWN_CHARS = 300


def needs_confirmation(key: str) -> bool:
    return key in CONFIRM_KEYS


def text_is_risky(key: str, value) -> bool:
    return key == "auto_reply_text" and isinstance(value, str) and contains_risky_content(value)


def _display(value) -> str:
    if isinstance(value, bool):
        return "on" if value else "off"
    shown = str(value)
    return shown if len(shown) <= _SHOWN_CHARS else shown[: _SHOWN_CHARS - 1] + "…"


async def ask(message: Message, key: str, value, lang: str) -> None:
    risky = text_is_risky(key, value)
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        action = await create_pending_action(
            session, user_id=owner.id, kind=_KIND,
            payload=json.dumps({"key": key, "value": value}, ensure_ascii=False),
        )
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("confirm.btn.apply", lang), callback_data=f"setc:yes:{action.id}"),
        InlineKeyboardButton(text=t("send.btn.cancel", lang), callback_data=f"setc:no:{action.id}"),
    )
    warning = t("confirm.risky_text", lang) if risky else ""
    await message.answer(
        t("confirm.setting", lang, key=html.escape(key), value=html.escape(_display(value)), warning=warning),
        reply_markup=kb.as_markup(),
    )


@router.callback_query(F.data.startswith("setc:no:"))
async def cb_no(callback: CallbackQuery, lang: str) -> None:
    action_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        await delete_pending_action(session, action_id)
    if callback.message:
        await callback.message.edit_text(t("confirm.declined", lang))
    await callback.answer()


@router.callback_query(F.data.startswith("setc:yes:"))
async def cb_yes(callback: CallbackQuery, lang: str) -> None:
    from src.bot.handlers.free_text import SETTING_FIELDS, _coerce_setting_value

    action_id = int(callback.data.split(":")[2])
    async with get_session() as session:
        action = await get_pending_action(session, action_id)
        if action is None or action.kind != _KIND:
            await callback.answer(t("send.action_missing", lang), show_alert=True)
            return
        payload = json.loads(action.payload)
        key, raw = payload["key"], payload["value"]
        spec = SETTING_FIELDS.get(key)
        value, err = (None, "unknown") if spec is None else _coerce_setting_value(spec, raw, key)
        await delete_pending_action(session, action_id)
        if err is None:
            owner = await get_or_create_user(session, callback.from_user.id)
            setattr(owner.settings, key, value)
    if callback.message:
        await callback.message.edit_text(
            t("confirm.applied", lang, key=html.escape(key)) if err is None else t("confirm.declined", lang)
        )
    await callback.answer()
