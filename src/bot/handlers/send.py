import html
import json
import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot.filters import OwnerOnly
from src.core.contact_resolver import ContactCandidate, resolve
from src.db.repo import (
    create_pending_action,
    delete_pending_action,
    get_contact,
    get_or_create_user,
    get_pending_action,
)
from src.db.session import get_session
from src.i18n import t
from src.llm.base import ChatMessage
from src.llm.router import build_provider
from src.userbot.manager import UserbotManager


logger = logging.getLogger(__name__)
router = Router(name="send")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


class SendStates(StatesGroup):
    waiting_edit = State()


PARSE_SYSTEM = (
    "Тебе дают свободную фразу-инструкцию вида «скажи Оле, что созвон в 8».\n"
    "Извлеки получателя и текст сообщения. Сообщение должно быть готово к отправке "
    "(в первом лице, без префиксов «передай», «скажи»).\n\n"
    'Возвращай ТОЛЬКО JSON: {"recipient": "...", "message": "..."}.\n'
    "Если не удаётся определить — верни поля null."
)


def _parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        return {}


def _confirm_keyboard(action_id: int, lang: str):
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("send.btn.send", lang), callback_data=f"send:confirm:{action_id}"),
        InlineKeyboardButton(text=t("send.btn.edit", lang), callback_data=f"send:edit:{action_id}"),
    )
    kb.row(InlineKeyboardButton(text=t("send.btn.cancel", lang), callback_data=f"send:cancel:{action_id}"))
    return kb.as_markup()


def _candidates_keyboard(candidates: list[ContactCandidate], message_text: str, lang: str):
    """Кнопки выбора получателя для send. callback_data: send:pick:<peer_id>:<action_id>
    Action создаётся уже после выбора, поэтому здесь храним сообщение в коротком кэше через FSM-data."""
    kb = InlineKeyboardBuilder()
    for c in candidates:
        kb.row(InlineKeyboardButton(
            text=f"{c.label()} · {c.score}",
            callback_data=f"send:pick:{c.peer_id}",
        ))
    kb.row(InlineKeyboardButton(text=t("send.btn.cancel", lang), callback_data="send:cancel:0"))
    return kb.as_markup()


@router.message(Command("send"))
async def cmd_send(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    userbot_manager: UserbotManager,
    lang: str,
) -> None:
    client = userbot_manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return
    raw = (command.args or "").strip()
    if not raw:
        await message.answer(t("send.usage", lang))
        return

    recipient_query: str | None = None
    text: str | None = None

    if "|" in raw:
        parts = raw.split("|", 1)
        recipient_query = parts[0].strip()
        text = parts[1].strip()

    if not recipient_query or not text:
        async with get_session() as session:
            owner = await get_or_create_user(session, message.from_user.id)
            provider = await build_provider(session, owner)
        if provider is None:
            await message.answer(t("send.need_key", lang))
            return
        parsed_raw = await provider.chat(
            [
                ChatMessage(role="system", content=PARSE_SYSTEM),
                ChatMessage(role="user", content=raw),
            ],
            heavy=False,
        )
        parsed = _parse_json(parsed_raw)
        recipient_query = parsed.get("recipient") or recipient_query
        text = parsed.get("message") or text

    if not recipient_query or not text:
        await message.answer(t("send.parse_failed", lang))
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
    candidates = await resolve(client, owner, recipient_query)
    if not candidates:
        await message.answer(t("send.not_found", lang, query=html.escape(recipient_query)))
        return

    if len(candidates) == 1 or candidates[0].score >= 90:
        await _create_and_confirm(message, owner_telegram_id=message.from_user.id,
                                  peer_id=candidates[0].peer_id, text=text,
                                  label=candidates[0].label(), lang=lang)
        return

    await state.set_data({"send_text": text})
    await message.answer(
        t("send.which", lang, text=html.escape(text[:80])),
        reply_markup=_candidates_keyboard(candidates, text, lang),
    )


async def _create_and_confirm(
    message: Message,
    *,
    owner_telegram_id: int,
    peer_id: int,
    text: str,
    label: str,
    lang: str,
) -> None:
    payload = json.dumps({"peer_id": peer_id, "text": text}, ensure_ascii=False)
    async with get_session() as session:
        owner = await get_or_create_user(session, owner_telegram_id)
        action = await create_pending_action(session, user_id=owner.id, kind="send_message", payload=payload)

    await message.answer(
        t("send.ready", lang, label=html.escape(label), text=html.escape(text)),
        reply_markup=_confirm_keyboard(action.id, lang),
    )


@router.callback_query(F.data.startswith("send:pick:"))
async def cb_pick(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    peer_id = int(callback.data.split(":")[2])
    data = await state.get_data()
    text = data.get("send_text")
    if not text:
        await callback.answer(t("send.session_lost_alert", lang), show_alert=True)
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        contact = await get_contact(session, owner, peer_id)
    label = contact.display_name if contact else str(peer_id)

    payload = json.dumps({"peer_id": peer_id, "text": text}, ensure_ascii=False)
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        action = await create_pending_action(session, user_id=owner.id, kind="send_message", payload=payload)

    await state.clear()
    if callback.message:
        await callback.message.edit_text(
            t("send.ready", lang, label=html.escape(label), text=html.escape(text)),
            reply_markup=_confirm_keyboard(action.id, lang),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("send:cancel:"))
async def cb_cancel(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    parts = callback.data.split(":")
    action_id = int(parts[2]) if len(parts) > 2 else 0
    if action_id:
        async with get_session() as session:
            await delete_pending_action(session, action_id)
    await state.clear()
    if callback.message:
        await callback.message.edit_text(t("send.cancelled", lang))
    await callback.answer()


@router.callback_query(F.data.startswith("send:edit:"))
async def cb_edit(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    action_id = int(callback.data.split(":")[2])
    await state.set_state(SendStates.waiting_edit)
    await state.set_data({"action_id": action_id})
    await callback.message.answer(t("send.ask_edit", lang))
    await callback.answer()


@router.message(SendStates.waiting_edit)
async def step_edit(message: Message, state: FSMContext, lang: str) -> None:
    new_text = (message.text or "").strip()
    if not new_text:
        await message.answer(t("send.empty_text", lang))
        return
    data = await state.get_data()
    action_id = data.get("action_id")
    async with get_session() as session:
        action = await get_pending_action(session, action_id)
        if action is None:
            await state.clear()
            await message.answer(t("send.session_lost", lang))
            return
        payload = json.loads(action.payload)
        payload["text"] = new_text
        action.payload = json.dumps(payload, ensure_ascii=False)
        peer_id = payload["peer_id"]

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        contact = await get_contact(session, owner, peer_id)
    label = contact.display_name if contact else str(peer_id)

    await state.clear()
    await message.answer(
        t("send.ready", lang, label=html.escape(label), text=html.escape(new_text)),
        reply_markup=_confirm_keyboard(action_id, lang),
    )


@router.callback_query(F.data.startswith("send:confirm:"))
async def cb_confirm(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    action_id = int(callback.data.split(":")[2])
    client = userbot_manager.get_client(callback.from_user.id)
    if client is None:
        await callback.answer(t("send.need_login_alert", lang), show_alert=True)
        return

    async with get_session() as session:
        action = await get_pending_action(session, action_id)
        if action is None:
            await callback.answer(t("send.action_missing", lang), show_alert=True)
            return
        payload = json.loads(action.payload)
        peer_id = payload["peer_id"]
        text = payload["text"]
        await delete_pending_action(session, action_id)

    try:
        entity = await client.get_entity(peer_id)
        await client.send_message(entity, text)
    except Exception as e:
        logger.exception("send_message failed")
        await callback.answer(t("send.error_alert", lang), show_alert=True)
        if callback.message:
            await callback.message.edit_text(t("send.failed", lang, error=html.escape(str(e))))
        return

    if callback.message:
        await callback.message.edit_text(t("send.sent", lang))
    await callback.answer(t("send.sent_alert", lang))
