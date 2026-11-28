from datetime import datetime

from sqlalchemy import text

from src.db.repo import fts_search, get_or_create_user, upsert_message
from src.db.session import engine, get_meta, get_session, init_db, set_meta


async def test_meta_roundtrip(db):
    assert await get_meta("k") is None
    await set_meta("k", "1")
    await set_meta("k", "2")
    assert await get_meta("k") == "2"


async def test_fts_follows_content_updates_but_not_flag_updates(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_message(
            session, user_id=owner.id, peer_id=5, message_id=1, sender_id=1, sender_name="Ann",
            is_outgoing=False, date=datetime(2026, 1, 1), kind="text", text="мебель для кухни",
        )
    async with get_session() as session:
        await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))
    async with get_session() as session:
        assert len(await fts_search(session, owner.id, "мебел")) == 1
        await upsert_message(
            session, user_id=owner.id, peer_id=5, message_id=1, sender_id=1, sender_name="Ann",
            is_outgoing=False, date=datetime(2026, 1, 1), kind="text", text="совсем другое",
        )
    async with get_session() as session:
        assert await fts_search(session, owner.id, "мебел") == []
        assert len(await fts_search(session, owner.id, "друг")) == 1


async def test_old_trigger_is_replaced_on_init(db):
    async with engine.begin() as conn:
        await conn.execute(text("DROP TRIGGER messages_fts_au"))
        await conn.execute(text("CREATE TRIGGER messages_fts_au AFTER UPDATE ON messages BEGIN SELECT 1; END"))
    await init_db()
    async with engine.connect() as conn:
        sql = (await conn.execute(text("SELECT sql FROM sqlite_master WHERE name='messages_fts_au'"))).scalar_one()
    assert "UPDATE OF" in sql


async def test_sqlite_runs_in_wal_mode_with_busy_timeout(db):
    async with engine.connect() as conn:
        assert (await conn.execute(text("PRAGMA journal_mode"))).scalar_one() == "wal"
        assert (await conn.execute(text("PRAGMA busy_timeout"))).scalar_one() >= 5000


async def test_a_base_from_before_the_failure_counter_gets_the_column(db):
    async with engine.begin() as conn:
        await conn.execute(text("DROP TRIGGER IF EXISTS messages_fts_au"))
        await conn.execute(text("ALTER TABLE messages DROP COLUMN transcript_failures"))
    await init_db()
    async with engine.connect() as conn:
        cols = {row[1] for row in await conn.execute(text("PRAGMA table_info(messages)"))}
    assert "transcript_failures" in cols
