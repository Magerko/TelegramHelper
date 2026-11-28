from datetime import datetime

from sqlalchemy import text

from src.core.search_service import hybrid_search
from src.db.repo import get_or_create_user, upsert_message
from src.config import settings
from src.db.session import control_bot_id, engine, get_meta, get_session, init_db, purge_bot_chat


def test_control_bot_id_comes_from_the_token():
    assert control_bot_id() == 123  # BOT_TOKEN in conftest is "123:test"


async def test_old_messages_of_the_bot_chat_are_removed_from_table_and_index_once(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        for peer, mid, body in [(123, 1, "sk-proj-SECRETKEY123 вот мой ключ"), (123, 2, "пароль 2FA hunter22"), (555, 1, "обычный чат про ключ")]:
            await upsert_message(
                session, user_id=owner.id, peer_id=peer, message_id=mid, sender_id=1, sender_name="x",
                is_outgoing=True, date=datetime(2026, 1, 1), kind="text", text=body,
            )
    assert len(await hybrid_search(owner, None, "SECRETKEY123")) == 1
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM app_meta WHERE key = 'bot_chat_purged'"))

    await init_db()  # next start

    assert await hybrid_search(owner, None, "SECRETKEY123") == []
    assert await hybrid_search(owner, None, "hunter22") == []
    assert len(await hybrid_search(owner, None, "ключ")) == 1  # other chats are untouched
    async with engine.connect() as conn:
        assert (await conn.execute(text("SELECT count(*) FROM messages"))).scalar_one() == 1


async def test_without_a_bot_id_nothing_is_marked_done_and_the_next_start_purges(db, monkeypatch):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_message(
            session, user_id=owner.id, peer_id=123, message_id=1, sender_id=1, sender_name="x",
            is_outgoing=True, date=datetime(2026, 1, 1), kind="text", text="sk-proj-SECRETKEY123",
        )
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM app_meta WHERE key = 'bot_chat_purged'"))

    monkeypatch.setattr(settings, "bot_token", "notatoken")
    assert await purge_bot_chat() == 0
    assert await get_meta("bot_chat_purged") is None  # not done, so not marked

    monkeypatch.setattr(settings, "bot_token", "123:test")
    assert await purge_bot_chat() == 1
    assert await get_meta("bot_chat_purged") == "1"
