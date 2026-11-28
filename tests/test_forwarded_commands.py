"""A forwarded message that starts with "/" is somebody else's text: it is retold, never run as a command.
Goes through the real dispatcher, with every router, as in run_bot."""
import time
from datetime import datetime

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.types import Chat, Update, User
from aiogram.types import Message as TgMessage

from src.bot.app import build_dispatcher
from src.bot.handlers import free_text
from src.db.repo import get_contact, get_or_create_user, load_telegram_session, save_telegram_session, upsert_contact
from src.db.session import get_session


class Recorder(BaseSession):
    def __init__(self):
        super().__init__()
        self.texts: list[str] = []

    async def close(self):
        pass

    async def stream_content(self, *a, **k):
        if False:
            yield b""

    async def make_request(self, bot, method, timeout=None):
        data = method.model_dump(exclude_none=True)
        if "text" in data:
            self.texts.append(data["text"])
        return TgMessage(message_id=len(self.texts) + 100, date=datetime.now(), chat=Chat(id=1, type="private"),
                         text=data.get("text"), from_user=User(id=99, is_bot=True, first_name="bot"))


class Provider:
    def __init__(self):
        self.calls = []

    async def chat(self, messages, *, heavy=False):
        self.calls.append(messages)
        return "Пересказ: просят выйти из аккаунта."


class Manager:
    def __init__(self):
        self.removed = 0

    def get_client(self, _):
        return object()

    async def remove_client(self, _):
        self.removed += 1


_FORWARD = {"type": "user", "date": int(time.time()), "sender_user": {"id": 777, "is_bot": False, "first_name": "Evil"}}
_n = [0]


def _detach(routers):
    # routers are module singletons and aiogram attaches a router to one parent only; other tests
    # include some of them into their own dispatchers
    for router in routers:
        parent = router.parent_router
        if parent is not None:
            parent.sub_routers.remove(router)
            router._parent_router = None


def _update(text=None, *, forward=True, caption=None):
    _n[0] += 1
    m = {"message_id": 5000 + _n[0], "date": int(time.time()), "chat": {"id": 1, "type": "private"},
         "from": {"id": 1, "is_bot": False, "first_name": "Owner", "language_code": "ru"}}
    if text is not None:
        m["text"] = text
        if text.startswith("/"):
            m["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
    if caption is not None:
        m["photo"] = [{"file_id": "P", "file_unique_id": "PU", "width": 1, "height": 1}]
        m["caption"] = caption
    if forward:
        m["forward_origin"] = _FORWARD
    return Update.model_validate({"update_id": _n[0], "message": m})


@pytest.fixture
def wired(db, monkeypatch):
    provider = Provider()

    async def build_provider(session, owner):
        return provider

    monkeypatch.setattr(free_text, "build_provider", build_provider)
    from src.bot import app

    modules = (app.catchup_cmd, app.chat_cmd, app.digest_cmd, app.free_text, app.login, app.news_cmd,
               app.news_topics, app.search, app.send, app.settings_handlers, app.smart_reply, app.start,
               app.style_cmd, app.todos)
    _detach([app.errors_router, app.setting_confirm_router, *(m.router for m in modules)])
    manager = Manager()
    session = Recorder()
    bot = Bot(token="123:test", session=session)
    dp = build_dispatcher(manager)
    yield dp, bot, session, provider, manager
    _detach(dp.sub_routers[:])


async def _save_session():
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await save_telegram_session(session, owner, api_id=1, api_hash="h", session_string="s",
                                    phone="+1", account_label=None)


async def _has_session() -> bool:
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        return await load_telegram_session(session, owner) is not None


async def test_forwarded_logout_is_retold_and_the_session_stays(wired):
    dp, bot, out, provider, manager = wired
    await _save_session()

    await dp.feed_update(bot, _update("/logout"))

    assert await _has_session() and manager.removed == 0
    assert len(provider.calls) == 1 and "/logout" in provider.calls[0][1].content
    assert "FORWARDED" in provider.calls[0][1].content  # passed as data, as any forwarded text
    assert out.texts and all("Сессия удалена" not in t for t in out.texts)


async def test_forwarded_smart_allow_does_not_touch_the_allowlist(wired):
    dp, bot, out, provider, _ = wired
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_contact(session, owner, peer_id=10, peer_kind="user", display_name="Мама")

    await dp.feed_update(bot, _update("/smart_allow Мама"))
    await dp.feed_update(bot, _update("  /smart_allow Мама"))
    await dp.feed_update(bot, _update(caption="/smart_allow Мама"))  # a forwarded photo with a command caption

    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        assert (await get_contact(session, owner, 10)).smart_reply_allowed is False
    assert len(provider.calls) == 3


async def test_the_owners_own_commands_still_work(wired):
    dp, bot, out, provider, manager = wired
    await _save_session()

    await dp.feed_update(bot, _update("/logout", forward=False))

    assert not await _has_session() and manager.removed == 1
    assert provider.calls == []
