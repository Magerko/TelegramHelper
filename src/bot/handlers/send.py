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
    action_ref,
    create_pending_action,
    find_pending_action,
    get_contact,
    get_or_create_user,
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


KIND = "send_message"


def _confirm_keyboard(ref: str, lang: str):
    """ref is action_ref(action): the id and the nonce of the pending send."""
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("send.btn.send", lang), callback_data=f"send:confirm:{ref}"),
        InlineKeyboardButton(text=t("send.btn.edit", lang), callback_data=f"send:edit:{ref}"),
    )
    kb.row(InlineKeyboardButton(text=t("send.btn.cancel", lang), callback_data=f"send:cancel:{ref}"))
    return kb.as_markup()


def _refusal(status: str, lang: str) -> str:
    return t("send.action_expired" if status == "expired" else "send.action_missing", lang)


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
        action = await create_pending_action(session, user_id=owner.id, kind=KIND, payload=payload)

    await message.answer(
        t("send.ready", lang, label=html.escape(label), text=html.escape(text)),
        reply_markup=_confirm_keyboard(action_ref(action), lang),
    )


@router.callback_query(F.data.startswith("send:pick:"))
async def cb_pick(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    raw_peer = callback.data.removeprefix("send:pick:")
    if not raw_peer.lstrip("-").isdigit():
        await callback.answer(t("send.action_missing", lang), show_alert=True)
        return
    peer_id = int(raw_peer)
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
        action = await create_pending_action(session, user_id=owner.id, kind=KIND, payload=payload)

    await state.clear()
    if callback.message:
        await callback.message.edit_text(
            t("send.ready", lang, label=html.escape(label), text=html.escape(text)),
            reply_markup=_confirm_keyboard(action_ref(action), lang),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("send:cancel:"))
async def cb_cancel(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    ref = callback.data.removeprefix("send:cancel:")
    if ref != "0":  # "0" is the cancel button of the recipient choice: nothing is pending yet
        async with get_session() as session:
            owner = await get_or_create_user(session, callback.from_user.id)
            # only the send this button was made for; another kind or a reused id is left alone
            action, status = await find_pending_action(session, ref, kind=KIND, user_id=owner.id)
            if action is not None:
                await session.delete(action)
        if action is None:  # not ours or already gone: the message must not claim a cancel that did not happen
            await callback.answer(_refusal(status, lang), show_alert=True)
            return
    await state.clear()
    if callback.message:
        await callback.message.edit_text(t("send.cancelled", lang))
    await callback.answer()


@router.callback_query(F.data.startswith("send:edit:"))
async def cb_edit(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    ref = callback.data.removeprefix("send:edit:")
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        action, status = await find_pending_action(session, ref, kind=KIND, user_id=owner.id)
    if action is None:
        await callback.answer(_refusal(status, lang), show_alert=True)
        return
    await state.set_state(SendStates.waiting_edit)
    await state.set_data({"action_ref": ref})
    await callback.message.answer(t("send.ask_edit", lang))
    await callback.answer()


@router.message(SendStates.waiting_edit)
async def step_edit(message: Message, state: FSMContext, lang: str) -> None:
    new_text = (message.text or "").strip()
    if not new_text:
        await message.answer(t("send.empty_text", lang))
        return
    data = await state.get_data()
    ref = data.get("action_ref")
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        action, status = await find_pending_action(session, ref, kind=KIND, user_id=owner.id)
        if action is None:
            await state.clear()
            await message.answer(_refusal(status, lang) if status == "expired" else t("send.session_lost", lang))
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
        reply_markup=_confirm_keyboard(ref, lang),
    )


@router.callback_query(F.data.startswith("send:confirm:"))
async def cb_confirm(callback: CallbackQuery, userbot_manager: UserbotManager, lang: str) -> None:
    ref = callback.data.removeprefix("send:confirm:")
    client = userbot_manager.get_client(callback.from_user.id)
    if client is None:
        await callback.answer(t("send.need_login_alert", lang), show_alert=True)
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        action, status = await find_pending_action(session, ref, kind=KIND, user_id=owner.id)
        if action is None:
            await callback.answer(_refusal(status, lang), show_alert=True)
            return
        payload = json.loads(action.payload)
        peer_id = payload["peer_id"]
        text = payload["text"]
        await session.delete(action)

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
