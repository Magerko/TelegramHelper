"""Confirmation buttons are tied to one action: its kind, a random nonce and a 24-hour lifetime."""
import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import text

from src.bot import setting_confirm
from src.bot.handlers import free_text, send
from src.db.models import PendingAction
from src.db.repo import create_pending_action, get_or_create_user
from src.db.session import get_session


def action_ref(action) -> str:
    # spelled out here rather than imported, so that this file also runs against a build without nonces
    nonce = getattr(action, "nonce", None)
    return f"{action.id}:{nonce}" if nonce is not None else str(action.id)


def button(data):
    return SimpleNamespace(data=data, from_user=SimpleNamespace(id=1),
                           message=SimpleNamespace(edit_text=AsyncMock(), answer=AsyncMock()), answer=AsyncMock())


def refused(cb) -> str:
    """The alert text of a refused press; fails if the press did something instead."""
    assert cb.message.edit_text.await_count == 0
    cb.answer.assert_awaited()
    assert cb.answer.await_args.kwargs.get("show_alert") is True
    return cb.answer.await_args.args[0]


class Client:
    def __init__(self):
        self.sent = []

    async def get_entity(self, peer):
        return peer

    async def send_message(self, entity, message):
        self.sent.append((entity, message))


class Manager:
    def __init__(self):
        self.client = Client()

    def get_client(self, _):
        return self.client


async def _action(kind, payload) -> PendingAction:
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        return await create_pending_action(session, user_id=owner.id, kind=kind, payload=json.dumps(payload))


async def _setting_action(key="auto_reply_enabled", value=True):
    return await _action("set_setting", {"key": key, "value": value})


async def _send_action(text="привет"):
    return await _action("send_message", {"peer_id": 42, "text": text})


async def _exists(action_id) -> bool:
    async with get_session() as session:
        return await session.get(PendingAction, action_id) is not None


async def _setting(key):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        return getattr(owner.settings, key)


async def test_a_button_older_than_24_hours_is_refused(db):
    action = await _setting_action()
    async with get_session() as session:
        await session.execute(text("UPDATE pending_actions SET created_at = :t"),
                              {"t": datetime.utcnow() - timedelta(hours=24, minutes=1)})

    cb = button(f"setc:yes:{action_ref(action)}")
    await setting_confirm.cb_yes(cb, "ru")

    assert "24" in refused(cb)
    assert await _setting("auto_reply_enabled") is False
    assert not await _exists(action.id)  # an expired action is dropped


async def test_a_fresh_button_still_works(db):
    action = await _setting_action()
    async with get_session() as session:
        await session.execute(text("UPDATE pending_actions SET created_at = :t"),
                              {"t": datetime.utcnow() - timedelta(hours=23)})
    cb = button(f"setc:yes:{action_ref(action)}")
    await setting_confirm.cb_yes(cb, "ru")
    assert await _setting("auto_reply_enabled") is True


async def test_an_old_button_does_not_fire_on_a_new_action_with_the_same_id(db):
    old = await _send_action()
    cancel = button(f"send:cancel:{action_ref(old)}")
    await send.cb_cancel(cancel, AsyncMock(), "ru")
    assert not await _exists(old.id)

    new = await _setting_action()
    assert new.id == old.id  # SQLite hands the freed id out again

    for data, handler in ((f"setc:yes:{old.id}:{old.nonce}", setting_confirm.cb_yes),
                          (f"setc:no:{old.id}:{old.nonce}", setting_confirm.cb_no)):
        cb = button(data)
        await handler(cb, "ru")
        refused(cb)
    assert await _exists(new.id) and await _setting("auto_reply_enabled") is False

    stale_send = button(f"send:confirm:{old.id}:{old.nonce}")
    manager = Manager()
    await send.cb_confirm(stale_send, manager, "ru")
    refused(stale_send)
    assert manager.client.sent == []


async def test_each_handler_accepts_only_its_own_kind(db):
    setting, outgoing = await _setting_action(), await _send_action()
    manager = Manager()

    cb = button(f"send:confirm:{action_ref(setting)}")
    await send.cb_confirm(cb, manager, "ru")  # used to fail with KeyError: 'peer_id'
    refused(cb)

    cb = button(f"send:edit:{action_ref(setting)}")
    await send.cb_edit(cb, AsyncMock(), "ru")
    refused(cb)

    cb = button(f"send:cancel:{action_ref(setting)}")
    await send.cb_cancel(cb, AsyncMock(), "ru")  # used to edit the message to "cancelled" and drop the buttons
    refused(cb)

    cb = button(f"setc:yes:{action_ref(outgoing)}")
    await setting_confirm.cb_yes(cb, "ru")
    refused(cb)

    cb = button(f"setc:no:{action_ref(outgoing)}")
    await setting_confirm.cb_no(cb, "ru")  # used to delete the pending send
    refused(cb)

    assert await _exists(setting.id) and await _exists(outgoing.id)
    assert manager.client.sent == [] and await _setting("auto_reply_enabled") is False

    ok = button(f"send:confirm:{action_ref(outgoing)}")
    await send.cb_confirm(ok, manager, "ru")
    assert manager.client.sent == [(42, "привет")]


async def test_a_wrong_nonce_is_refused(db):
    action = await _setting_action()
    cb = button(f"setc:yes:{action.id}:{'0' * len(action.nonce)}")
    await setting_confirm.cb_yes(cb, "ru")
    refused(cb)
    assert await _setting("auto_reply_enabled") is False


@pytest.mark.parametrize("data", [
    "setc:yes:abc", "setc:yes:", "setc:yes:1", "setc:yes:1:2:3", "setc:yes:-1:x", "setc:yes:99999999999999999999:ab",
    "setc:no:abc",
])
async def test_malformed_setting_buttons_get_a_polite_refusal(db, data):
    await _setting_action()
    cb = button(data)
    await (setting_confirm.cb_yes if data.startswith("setc:yes") else setting_confirm.cb_no)(cb, "ru")
    assert "не найдено" in refused(cb)


@pytest.mark.parametrize("data", ["send:confirm:abc", "send:confirm:7", "send:edit:abc", "send:pick:abc"])
async def test_malformed_send_buttons_get_a_polite_refusal(db, data):
    cb = button(data)
    if data.startswith("send:confirm"):
        await send.cb_confirm(cb, Manager(), "ru")
    elif data.startswith("send:edit"):
        await send.cb_edit(cb, AsyncMock(), "ru")
    else:
        await send.cb_pick(cb, AsyncMock(), "ru")
    refused(cb)


async def test_the_agent_cannot_set_a_template_longer_than_in_settings(db):
    message = SimpleNamespace(text="x", from_user=SimpleNamespace(id=1), answer=AsyncMock(), forward_origin=None)

    await free_text._exec_set_setting({"key": "auto_reply_text", "value": "a" * 1001}, message, "ru")
    assert "1000" in message.answer.await_args.args[0]
    assert "reply_markup" not in message.answer.await_args.kwargs

    await free_text._exec_set_setting({"key": "auto_reply_text", "value": "a" * 1000}, message, "ru")
    assert "reply_markup" in message.answer.await_args.kwargs  # within the limit: asks for the button


async def test_unusual_digits_and_letters_in_a_button_are_refused_not_raised(db):
    action = await _setting_action()
    for data in (f"setc:yes:²:{action.nonce}", f"setc:yes:١:{action.nonce}",
                 f"setc:yes:{action.id}:é", f"setc:yes:{action.id}:{action.nonce[:-1]}é",
                 f"setc:yes:{action.id}:{action.nonce.upper()}"):
        cb = button(data)
        await setting_confirm.cb_yes(cb, "ru")  # used to raise ValueError / TypeError
        assert "не найдено" in refused(cb)
    assert await _setting("auto_reply_enabled") is False and await _exists(action.id)


async def test_cancel_of_a_real_send_still_cancels(db):
    outgoing = await _send_action()
    cb = button(f"send:cancel:{action_ref(outgoing)}")
    await send.cb_cancel(cb, AsyncMock(), "ru")
    cb.message.edit_text.assert_awaited_once()
    assert not await _exists(outgoing.id)


async def test_another_owners_action_is_not_found(db):
    """find_pending_action must check who the action belongs to, not only its id and nonce."""
    async with get_session() as session:
        stranger = await get_or_create_user(session, 2)
        foreign = await create_pending_action(session, user_id=stranger.id, kind="send_message",
                                              payload=json.dumps({"peer_id": 42, "text": "x"}))
    manager = Manager()
    cb = button(f"send:confirm:{action_ref(foreign)}")  # pressed by owner 1
    await send.cb_confirm(cb, manager, "ru")
    refused(cb)
    assert manager.client.sent == [] and await _exists(foreign.id)

    from src.db.repo import find_pending_action
    async with get_session() as session:
        mine = await get_or_create_user(session, 1)
        assert (await find_pending_action(session, action_ref(foreign), kind="send_message", user_id=mine.id))[0] is None
