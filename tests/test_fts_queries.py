import sqlite3
from datetime import datetime

import pytest
from sqlalchemy import text

from src.core.search_service import hybrid_search
from src.db.repo import _fts_query_for, fts_search, get_or_create_user, upsert_message
from src.db.session import engine, get_session, init_db, set_meta


@pytest.mark.parametrize("query", [
    "wi-fi", "кто-то", "Санкт-Петербург", "-договор", "e-mail Пети", "a AND b", "кавычки \"x\"", "near(", "x_y",
    "AT&T", "50%", "(", "*", "NOT", "foo:bar", "{x}", "^start", "a+b", "who's",
])
async def test_no_user_input_can_break_the_fts_query(db, query):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_message(
            session, user_id=owner.id, peer_id=1, message_id=1, sender_id=1, sender_name="x", is_outgoing=False,
            date=datetime(2026, 1, 1), kind="text", text="настроить wi-fi роутер, e-mail от Пети, Санкт-Петербург",
        )
        await fts_search(session, owner.id, query)  # must not raise
    await hybrid_search(owner, None, query)


async def test_hyphenated_words_are_found(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        for i, body in enumerate(["настроить wi-fi роутер", "кто-то звонил", "поехали в Санкт-Петербург", "другое"], 1):
            await upsert_message(
                session, user_id=owner.id, peer_id=1, message_id=i, sender_id=1, sender_name="x", is_outgoing=False,
                date=datetime(2026, 1, 1), kind="text", text=body,
            )
    for query, expected in [("wi-fi", {1}), ("кто-то", {2}), ("Санкт-Петербург", {3}), ("-договор", set())]:
        hits = await hybrid_search(owner, None, query)
        assert {h.message_id for h in hits} == expected, query


async def test_yo_and_ye_find_each_other(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        for i, body in enumerate(["Купили ёлку", "Привезли елку", "Ёжик в тумане"], 1):
            await upsert_message(
                session, user_id=owner.id, peer_id=1, message_id=i, sender_id=1, sender_name="x", is_outgoing=False,
                date=datetime(2026, 1, 1), kind="text", text=body,
            )
    for query in ("елк", "ёлк", "елку", "ёлку"):
        assert {h.message_id for h in await hybrid_search(owner, None, query)} == {1, 2}, query
    assert {h.message_id for h in await hybrid_search(owner, None, "ежик")} == {3}


async def test_rows_indexed_before_the_fold_are_reindexed_by_the_migration(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    # emulate an old installation: old unfolded trigger, row indexed with "ё", no migration marker
    async with engine.begin() as conn:
        await conn.execute(text("DROP TRIGGER messages_fts_ai"))
        await conn.execute(text(
            "CREATE TRIGGER messages_fts_ai AFTER INSERT ON messages BEGIN "
            "INSERT INTO messages_fts(rowid, text, transcript, extracted_text, sender_name) "
            "VALUES (new.id, new.text, new.transcript, new.extracted_text, new.sender_name); END"
        ))
        await conn.execute(text("DELETE FROM app_meta WHERE key = 'fts_fold'"))
    async with get_session() as session:
        await upsert_message(
            session, user_id=owner.id, peer_id=1, message_id=1, sender_id=1, sender_name="x", is_outgoing=False,
            date=datetime(2026, 1, 1), kind="text", text="Купили ёлку",
        )
    assert await hybrid_search(owner, None, "елку") == []  # the old index cannot do it

    await init_db()  # next start

    assert [h.message_id for h in await hybrid_search(owner, None, "елку")] == [1]
    # and later edits/deletes stay consistent with the rebuilt index
    async with get_session() as session:
        await session.execute(text("DELETE FROM messages"))
    assert await hybrid_search(owner, None, "елку") == []
