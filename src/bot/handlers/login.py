import asyncio
import html
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from telethon.errors import (
    ApiIdInvalidError,
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    PhoneNumberInvalidError,
    SessionPasswordNeededError,
)

from src.bot.filters import OwnerOnly
from src.bot.qr import render_qr_png
from src.bot.states import LoginStates
from src.db.repo import (
    delete_telegram_session,
    get_or_create_user,
    load_telegram_session,
    save_telegram_session,
)
from src.db.session import get_session
from src.i18n import t
from src.userbot.manager import UserbotManager


logger = logging.getLogger(__name__)
router = Router(name="login")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


QR_ATTEMPTS = 4
QR_WAIT_SECONDS = 50


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext, userbot_manager: UserbotManager, lang: str) -> None:
    current = await state.get_state()
    if current is None:
        await message.answer(t("common.nothing_to_cancel", lang))
        return
    await userbot_manager.cancel_pending(message.from_user.id)
    await state.clear()
    await message.answer(t("common.cancelled", lang))


@router.message(Command("logout"))
async def cmd_logout(message: Message, userbot_manager: UserbotManager, lang: str) -> None:
    tg_id = message.from_user.id
    await userbot_manager.remove_client(tg_id)
    async with get_session() as session:
        user = await get_or_create_user(session, tg_id)
        await delete_telegram_session(session, user)
    await message.answer(t("login.logged_out", lang))


@router.message(Command("login"))
async def cmd_login(message: Message, state: FSMContext, userbot_manager: UserbotManager, lang: str) -> None:
    tg_id = message.from_user.id

    async with get_session() as session:
        user = await get_or_create_user(session, tg_id)
        existing = await load_telegram_session(session, user)

    if existing is not None and userbot_manager.get_client(tg_id) is not None:
        await message.answer(t("login.already", lang))
        return

    await state.set_state(LoginStates.api_id)
    await message.answer(t("login.start", lang, hint=t("login.cancel_hint", lang)))


@router.message(LoginStates.api_id)
async def step_api_id(message: Message, state: FSMContext, lang: str) -> None:
    text = (message.text or "").strip()
    if not text.isdigit():
        await message.answer(t("login.bad_api_id", lang))
        return
    await state.update_data(api_id=int(text))
    await state.set_state(LoginStates.api_hash)
    await message.answer(t("login.ask_api_hash", lang))


@router.message(LoginStates.api_hash)
async def step_api_hash(message: Message, state: FSMContext, lang: str) -> None:
    text = (message.text or "").strip()
    if len(text) != 32 or not all(c in "0123456789abcdefABCDEF" for c in text):
        await message.answer(t("login.bad_api_hash", lang))
        return
    await state.update_data(api_hash=text)
    await state.set_state(LoginStates.method)
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text=t("login.btn.code", lang), callback_data="login:code"),
        InlineKeyboardButton(text=t("login.btn.qr", lang), callback_data="login:qr"),
    )
    try:
        await message.delete()  # the hash is a secret; do not leave it in the chat
    except Exception:
        pass
    await message.answer(t("login.choose_method", lang), reply_markup=kb.as_markup())


@router.callback_query(LoginStates.method, F.data == "login:code")
async def cb_method_code(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(LoginStates.phone)
    await callback.message.answer(t("login.ask_phone", lang))
    await callback.answer()


@router.callback_query(LoginStates.method, F.data == "login:qr")
async def cb_method_qr(
    callback: CallbackQuery, state: FSMContext, userbot_manager: UserbotManager, lang: str
) -> None:
    await callback.answer()
    tg_id = callback.from_user.id
    data = await state.get_data()
    pending = userbot_manager.start_pending(tg_id, data["api_id"], data["api_hash"])
    await state.set_state(LoginStates.qr_wait)

    try:
        await pending.client.connect()
        qr = await pending.client.qr_login()
        pending.qr = qr
    except ApiIdInvalidError:
        await userbot_manager.cancel_pending(tg_id)
        await state.clear()
        await callback.message.answer(t("login.err_api", lang))
        return
    except Exception:
        logger.exception("qr_login failed")
        await userbot_manager.cancel_pending(tg_id)
        await state.clear()
        await callback.message.answer(t("login.err_signin", lang))
        return

    for attempt in range(QR_ATTEMPTS):
        photo = BufferedInputFile(render_qr_png(qr.url), filename="login-qr.png")
        sent = await callback.message.answer_photo(
            photo, caption=t("login.qr_caption", lang, hint=t("login.cancel_hint", lang)),
        )
        try:
            await qr.wait(timeout=QR_WAIT_SECONDS)
        except asyncio.TimeoutError:
            # the token lives about a minute: replace the picture with a fresh one
            try:
                await sent.delete()
            except Exception:
                pass
            if userbot_manager.get_pending(tg_id) is None:
                return  # /cancel arrived while waiting
            try:
                await qr.recreate()
            except Exception:
                logger.exception("qr recreate failed")
                break
            continue
        except SessionPasswordNeededError:
            # the QR was scanned: the picture is of no use now and must not stay in the chat
            try:
                await sent.delete()
            except Exception:
                pass
            await state.set_state(LoginStates.password_2fa)
            await callback.message.answer(t("login.ask_2fa", lang))
            return
        except Exception:
            try:
                await sent.delete()  # a login QR must not stay in the chat, whatever went wrong
            except Exception:
                pass
            if userbot_manager.get_pending(tg_id) is None:
                return  # cancelled: the client was disconnected under us
            logger.exception("qr wait failed")
            await userbot_manager.cancel_pending(tg_id)
            await state.clear()
            await callback.message.answer(t("login.err_signin", lang))
            return
        try:
            await sent.delete()
        except Exception:
            pass
        await _finalize_login(callback.message, state, userbot_manager, lang, tg_id)
        return

    await userbot_manager.cancel_pending(tg_id)
    await state.clear()
    await callback.message.answer(t("login.qr_timeout", lang))


@router.message(LoginStates.phone)
async def step_phone(message: Message, state: FSMContext, userbot_manager: UserbotManager, lang: str) -> None:
    phone = (message.text or "").strip().replace(" ", "")
    if not phone.startswith("+") or not phone[1:].isdigit() or len(phone) < 8:
        await message.answer(t("login.bad_phone", lang))
        return

    data = await state.get_data()
    api_id: int = data["api_id"]
    api_hash: str = data["api_hash"]

    pending = userbot_manager.start_pending(message.from_user.id, api_id, api_hash)
    pending.phone = phone

    try:
        await pending.client.connect()
        sent = await pending.client.send_code_request(phone)
        pending.phone_code_hash = sent.phone_code_hash
    except PhoneNumberInvalidError:
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.err_phone", lang))
        return
    except ApiIdInvalidError:
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.err_api", lang))
        return
    except FloodWaitError as e:
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.err_flood", lang, seconds=e.seconds))
        return
    except Exception:
        logger.exception("send_code_request failed")
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.err_send_code", lang))
        return

    await state.set_state(LoginStates.code)
    await message.answer(t("login.code_sent", lang))


@router.message(LoginStates.code)
async def step_code(message: Message, state: FSMContext, userbot_manager: UserbotManager, lang: str) -> None:
    raw = (message.text or "").strip()
    code = "".join(ch for ch in raw if ch.isdigit())
    if not code:
        await message.answer(t("login.no_digits", lang))
        return

    pending = userbot_manager.get_pending(message.from_user.id)
    if pending is None:
        await state.clear()
        await message.answer(t("login.lost", lang))
        return

    try:
        await pending.client.sign_in(
            phone=pending.phone,
            code=code,
            phone_code_hash=pending.phone_code_hash,
        )
    except SessionPasswordNeededError:
        await state.set_state(LoginStates.password_2fa)
        await message.answer(t("login.ask_2fa", lang))
        return
    except PhoneCodeInvalidError:
        await message.answer(t("login.bad_code", lang))
        return
    except PhoneCodeExpiredError:
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.code_expired", lang))
        return
    except Exception:
        logger.exception("sign_in failed")
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.err_signin", lang))
        return

    await _finalize_login(message, state, userbot_manager, lang, message.from_user.id)


@router.message(LoginStates.password_2fa)
async def step_2fa(message: Message, state: FSMContext, userbot_manager: UserbotManager, lang: str) -> None:
    password = (message.text or "").strip()
    if not password:
        await message.answer(t("login.empty_password", lang))
        return

    pending = userbot_manager.get_pending(message.from_user.id)
    if pending is None:
        await state.clear()
        await message.answer(t("login.lost", lang))
        return

    # The password is removed from the chat whatever the outcome, including a typo.
    try:
        await message.delete()
    except Exception:
        pass

    try:
        await pending.client.sign_in(password=password)
    except PasswordHashInvalidError:
        await message.answer(t("login.bad_password", lang))
        return
    except Exception:
        logger.exception("2FA sign_in failed")
        await userbot_manager.cancel_pending(message.from_user.id)
        await state.clear()
        await message.answer(t("login.err_signin", lang))
        return

    await _finalize_login(message, state, userbot_manager, lang, message.from_user.id)


async def _finalize_login(
    message: Message, state: FSMContext, userbot_manager: UserbotManager, lang: str, tg_id: int
) -> None:
    pending = userbot_manager.clear_pending(tg_id)
    if pending is None:
        await state.clear()
        await message.answer(t("login.went_wrong", lang))
        return

    me = await pending.client.get_me()
    label_parts = [p for p in [getattr(me, "first_name", None), getattr(me, "last_name", None)] if p]
    label = " ".join(label_parts) or (me.username or str(me.id))
    session_string = pending.client.session.save()

    async with get_session() as session:
        user = await get_or_create_user(session, tg_id)
        await save_telegram_session(
            session,
            user,
            api_id=pending.api_id,
            api_hash=pending.api_hash,
            session_string=session_string,
            phone=pending.phone or getattr(me, "phone", None) or "",
            account_label=label,
        )

    userbot_manager.register_client(tg_id, pending.client)
    await state.clear()
    await message.answer(t("login.done", lang, label=html.escape(label)))
