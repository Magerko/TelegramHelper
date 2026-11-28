import asyncio
from datetime import datetime, timedelta

import pytest
from telethon.tl.types import User as TgUser, UserStatusOffline

from src.bot.handlers import free_text
from src.core.setting_limits import NUMERIC_RANGES, clamp
from src.db.models import AutoReplyLog
from src.db.repo import get_or_create_user
from src.db.session import get_session
from src.userbot import auto_reply as ar


class FakeClient:
    async def get_me(self):
        return TgUser(id=1, first_name="Owner", status=UserStatusOffline(was_online=None))


class FakeMsg:
    def __init__(self, text):
        self.out, self.text, self.message = False, text, text


class FakeEvent:
    is_private = True
    chat_id = 777

    def __init__(self, sent, text="hi", sender_id=777):
        self.message = FakeMsg(text)
        self._sent, self._sender_id = sent, sender_id

    async def get_sender(self):
        return TgUser(id=self._sender_id, first_name="Friend", contact=True, bot=False)

    async def respond(self, text):
        await asyncio.sleep(0.05)  # network round trip
        self._sent.append(text)


async def _enable(**overrides):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        owner.settings.auto_reply_enabled = True
        owner.settings.auto_reply_mode = "static"
        for k, v in overrides.items():
            setattr(owner.settings, k, v)
    return owner


async def test_a_burst_of_messages_gets_one_reply(db):
    await _enable()
    sent: list[str] = []
    handler = await ar._make_handler(FakeClient(), 1)

    await asyncio.gather(*[handler(FakeEvent(sent, f"m{i}")) for i in range(5)])

    assert len(sent) == 1


async def test_daily_limits_per_contact_and_overall(db):
    owner = await _enable(auto_reply_cooldown_min=1, auto_reply_daily_per_peer=2, auto_reply_daily_total=3)
    async with get_session() as session:
        for _ in range(2):  # two old replies to contact 777, outside the cooldown but inside 24 h
            session.add(AutoReplyLog(user_id=owner.id, peer_id=777, reply_text="x",
                                     created_at=datetime.utcnow() - timedelta(hours=3)))
    sent: list[str] = []
    handler = await ar._make_handler(FakeClient(), 1)

    await handler(FakeEvent(sent))
    assert sent == []  # contact 777 is at its limit

    await handler(FakeEvent(sent, sender_id=778))
    assert len(sent) == 1  # another contact is fine: 3 replies overall now
    await handler(FakeEvent(sent, sender_id=779))
    assert len(sent) == 1  # the overall cap of 3 is reached


async def test_replies_older_than_a_day_do_not_count(db):
    owner = await _enable(auto_reply_cooldown_min=1, auto_reply_daily_per_peer=1)
    async with get_session() as session:
        session.add(AutoReplyLog(user_id=owner.id, peer_id=777, reply_text="x",
                                 created_at=datetime.utcnow() - timedelta(hours=30)))
    sent: list[str] = []
    await (await ar._make_handler(FakeClient(), 1))(FakeEvent(sent))
    assert len(sent) == 1


def test_cooldown_is_limited_to_one_minute_through_seven_days():
    assert ar.effective_cooldown(0) == 1
    assert ar.effective_cooldown(10**15) == 7 * 24 * 60  # used to raise OverflowError in timedelta
    assert clamp("auto_reply_cooldown_min", -5) == 1


@pytest.mark.parametrize("value,ok", [(1, True), (10080, True), (0, False), (10081, False), (10**15, False), ("abc", False)])
def test_agent_cannot_set_a_cooldown_outside_the_range(value, ok):
    result, err = free_text._coerce_setting_value("int", value, "auto_reply_cooldown_min")
    assert (err is None) is ok
    if not ok:
        assert err.startswith(("ft.err.range", "ft.err.int"))


def test_ranges_are_defined_for_every_numeric_setting():
    assert {"auto_reply_cooldown_min", "auto_reply_daily_per_peer", "auto_reply_daily_total"} <= set(NUMERIC_RANGES)


def test_limit_labels_say_24_hours_not_a_calendar_day():
    from src.i18n import SUPPORTED, t

    for lang in SUPPORTED:
        for key in ("settings.btn.limit_peer", "settings.btn.limit_total", "settings.auto_reply.limits"):
            label = t(key, lang, n=3, per_peer=3, total=30)
            assert "24" in label, (lang, key, label)
