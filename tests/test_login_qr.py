import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage
from telethon.errors import PasswordHashInvalidError, SessionPasswordNeededError

from src.bot.handlers.login import cb_method_qr, step_2fa
from src.bot.qr import render_qr_png
from src.bot.states import LoginStates
from src.db.repo import get_or_create_user, load_telegram_session
from src.db.session import get_session
from src.userbot.manager import PendingLogin, UserbotManager


class FakeQR:
    url = "tg://login?token=abc"

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.recreated = 0

    async def wait(self, timeout=None):
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    async def recreate(self):
        self.recreated += 1


class FakeClient:
    def __init__(self, qr):
        self._qr = qr
        self.session = SimpleNamespace(save=lambda: "session-string")

    async def connect(self):
        pass

    async def disconnect(self):
        pass

    async def qr_login(self):
        return self._qr

    async def get_me(self):
        return SimpleNamespace(first_name="Ann", last_name=None, username=None, id=5, phone="79990000000")


class FakeManager(UserbotManager):
    def __init__(self, client):
        super().__init__()
        self._fake_client = client
        self.registered = []

    def start_pending(self, telegram_id, api_id, api_hash):
        pending = PendingLogin(client=self._fake_client, api_id=api_id, api_hash=api_hash)
        self._pending[telegram_id] = pending
        return pending

    def register_client(self, telegram_id, client):
        self.registered.append(telegram_id)


async def _setup(outcomes):
    qr = FakeQR(outcomes)
    manager = FakeManager(FakeClient(qr))
    state = FSMContext(MemoryStorage(), StorageKey(bot_id=1, chat_id=1, user_id=1))
    await state.set_state(LoginStates.method)
    await state.update_data(api_id=123, api_hash="a" * 32)
    sent = SimpleNamespace(delete=AsyncMock())
    callback = SimpleNamespace(
        answer=AsyncMock(),
        from_user=SimpleNamespace(id=1),
        message=SimpleNamespace(answer=AsyncMock(), answer_photo=AsyncMock(return_value=sent)),
    )
    return qr, manager, state, callback


def test_qr_png_is_a_png():
    assert render_qr_png("tg://login?token=abc").startswith(b"\x89PNG")


async def test_qr_login_refreshes_expired_code_and_saves_session(db):
    qr, manager, state, callback = await _setup([asyncio.TimeoutError(), SimpleNamespace(id=5)])

    await cb_method_qr(callback, state, manager, "en")

    assert callback.message.answer_photo.await_count == 2  # a fresh picture after the timeout
    assert qr.recreated == 1
    assert manager.registered == [1]
    assert await state.get_state() is None
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        creds = await load_telegram_session(session, owner)
    assert creds == (123, "a" * 32, "session-string")
    assert "Ann" in callback.message.answer.await_args.args[0]


async def test_qr_login_moves_to_password_step_when_2fa_is_enabled(db):
    qr, manager, state, callback = await _setup([SessionPasswordNeededError(request=None)])

    await cb_method_qr(callback, state, manager, "ru")

    assert await state.get_state() == LoginStates.password_2fa.state
    assert manager.get_pending(1) is not None  # kept for the password step
    assert manager.registered == []
    callback.message.answer_photo.return_value.delete.assert_awaited()  # the scanned QR is removed


async def test_a_wrong_2fa_password_is_deleted_from_the_chat_too():
    class Client:
        async def sign_in(self, password=None, **kw):
            raise PasswordHashInvalidError(request=None)

    manager = FakeManager(Client())
    manager.start_pending(1, 1, "a" * 32)
    state = FSMContext(MemoryStorage(), StorageKey(bot_id=1, chat_id=1, user_id=1))
    await state.set_state(LoginStates.password_2fa)
    message = SimpleNamespace(text="hunter2", from_user=SimpleNamespace(id=1), delete=AsyncMock(), answer=AsyncMock())

    await step_2fa(message, state, manager, "en")

    message.delete.assert_awaited_once()
    assert await state.get_state() == LoginStates.password_2fa.state  # may try again


async def test_the_qr_picture_is_deleted_when_waiting_fails(db):
    qr, manager, state, callback = await _setup([ConnectionError("network is down")])

    await cb_method_qr(callback, state, manager, "en")

    callback.message.answer_photo.return_value.delete.assert_awaited()
    assert await state.get_state() is None
