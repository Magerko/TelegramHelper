from types import SimpleNamespace
from unittest.mock import AsyncMock

from src.bot.handlers import smart_reply
from src.db.repo import get_contact, get_or_create_user, upsert_contact
from src.db.session import get_session


class Manager:
    def get_client(self, _):
        return object()


async def seed(*names):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        for i, name in enumerate(names, 1):
            await upsert_contact(session, owner, peer_id=i, peer_kind="user", display_name=name)


async def allowed(peer_id):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        return (await get_contact(session, owner, peer_id)).smart_reply_allowed


def message():
    return SimpleNamespace(from_user=SimpleNamespace(id=1), answer=AsyncMock())


def button(data):
    return SimpleNamespace(data=data, from_user=SimpleNamespace(id=1),
                           message=SimpleNamespace(edit_text=AsyncMock()), answer=AsyncMock())


async def test_a_fuzzy_match_is_not_applied_without_a_button_press(db):
    await seed("Анна Петрова", "Антон Иванов")
    msg = message()

    await smart_reply._start(msg, SimpleNamespace(args="Ана"), Manager(), "ru", True)

    assert await allowed(1) is False and await allowed(2) is False  # nothing is granted yet
    markup = msg.answer.await_args.kwargs["reply_markup"]
    buttons = [b.callback_data for row in markup.inline_keyboard for b in row]
    assert "smart:set:1:1" in buttons and "smart:cancel" in buttons

    cb = button("smart:set:1:1")
    await smart_reply.cb_set(cb, "ru")
    assert await allowed(1) is True and await allowed(2) is False
    assert "Анна Петрова" in cb.message.edit_text.await_args.args[0]


async def test_an_exact_name_is_applied_at_once(db):
    await seed("Анна Петрова")
    await smart_reply._start(message(), SimpleNamespace(args="Анна Петрова"), Manager(), "ru", True)
    assert await allowed(1) is True


async def test_html_in_contact_names_is_escaped(db):
    await seed("Eve <script>x</script>", "Eva <b>bold</b>")
    msg = message()
    await smart_reply._start(msg, SimpleNamespace(args="Ev"), Manager(), "en", True)
    shown = msg.answer.await_args.args[0]
    assert "<b>bold" not in shown and "&lt;b&gt;bold" in shown


async def test_deny_clears_the_flag_through_the_same_confirmation(db):
    await seed("Анна Петрова", "Антон Иванов")
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        (await get_contact(session, owner, 1)).smart_reply_allowed = True
    await smart_reply._start(message(), SimpleNamespace(args="Ана"), Manager(), "ru", False)
    assert await allowed(1) is True  # still allowed until the button is pressed
    await smart_reply.cb_set(button("smart:set:0:1"), "ru")
    assert await allowed(1) is False
