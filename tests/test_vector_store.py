from datetime import datetime

import pytest
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from sqlalchemy import select, text

from src.core.vector_store import COLLECTION, INDEX_SCHEMA_VERSION, VectorStore, point_id
from src.db.models import Message
from src.db.repo import get_or_create_user, upsert_message
from src.db.session import get_meta, get_session


def test_point_id_is_stable_and_does_not_collide_on_big_telegram_ids():
    # Real ids: supergroups are -100xxxxxxxxxx, message ids and user ids exceed 24 bits.
    a = point_id(1, -1001234567890, 5)
    b = point_id(1, -1009876543210, 5)
    c = point_id(1, -1001234567890 + (1 << 24), 5)  # same low 24 bits as the first one
    d = point_id(1, 10, (1 << 24) + 7)
    e = point_id(1, 10, 7)
    assert len({a, b, c, d, e}) == 5
    assert a == point_id(1, -1001234567890, 5)


def _vec(n: int, hot: int) -> list[float]:
    v = [0.0] * n
    v[hot] = 1.0
    return v


async def _seed_messages(flagged: bool) -> None:
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        for mid in (1, 2, 3):
            await upsert_message(
                session, user_id=owner.id, peer_id=500, message_id=mid, sender_id=1,
                sender_name="x", is_outgoing=False, date=datetime(2026, 1, 1), kind="text", text=f"m{mid}",
            )
    if flagged:
        async with get_session() as session:
            await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))


async def _flags() -> list[bool]:
    async with get_session() as session:
        rows = await session.execute(select(Message.indexed_in_vector).order_by(Message.id))
        return [bool(r) for r in rows.scalars().all()]


async def test_old_index_is_dropped_and_flags_reset_once(db):
    await _seed_messages(flagged=True)
    client = QdrantClient(":memory:")
    # collection written by the old layout: integer ids that collided
    client.create_collection(COLLECTION, vectors_config=qmodels.VectorParams(size=4, distance=qmodels.Distance.COSINE))
    client.upsert(COLLECTION, points=[qmodels.PointStruct(id=123, vector=_vec(4, 0), payload={"user_id": 1})])

    store = VectorStore(client)
    await store.ensure_schema()

    assert COLLECTION not in {c.name for c in client.get_collections().collections}
    assert await _flags() == [False, False, False]
    assert await get_meta("vector_index_schema") == str(INDEX_SCHEMA_VERSION)

    # reindexing finished and the app restarts: nothing must be reset again
    async with get_session() as session:
        await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))
    await store.upsert(user_id=1, peer_id=500, peer_name="p", message_id=1, text="m1",
                       date_iso=None, embedding=_vec(4, 1))
    await _reset_flags_marker()
    await VectorStore(client).ensure_schema()
    assert await _flags() == [True, True, True]


async def _reset_flags_marker() -> None:
    # upsert into a fresh collection resets flags (see test below); restore them to emulate a finished /index
    async with get_session() as session:
        await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))


async def test_missing_collection_with_set_flags_triggers_reindex(db):
    await _seed_messages(flagged=True)
    store = VectorStore(QdrantClient(":memory:"))
    await store.ensure_schema()  # first run: stored version is empty
    async with get_session() as session:
        await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))
    await VectorStore(QdrantClient(":memory:")).ensure_schema()  # version ok, collection gone
    assert await _flags() == [False, False, False]


async def test_dimension_change_recreates_collection_and_resets_flags(db):
    await _seed_messages(flagged=False)
    client = QdrantClient(":memory:")
    store = VectorStore(client)
    await store.ensure_schema()
    await store.upsert(user_id=1, peer_id=500, peer_name="p", message_id=1, text="m1",
                       date_iso=None, embedding=_vec(4, 0))
    await _reset_flags_marker()

    await store.upsert(user_id=1, peer_id=500, peer_name="p", message_id=2, text="m2",
                       date_iso=None, embedding=_vec(8, 0))

    assert client.get_collection(COLLECTION).config.params.vectors.size == 8
    assert client.count(COLLECTION).count == 1
    assert await _flags() == [False, False, False]


async def test_search_after_restart_and_with_foreign_dimension(db):
    client = QdrantClient(":memory:")
    store = VectorStore(client)
    await store.ensure_schema()
    await store.upsert(user_id=1, peer_id=500, peer_name="p", message_id=1, text="hello",
                       date_iso=None, embedding=_vec(4, 2))
    await store.upsert(user_id=1, peer_id=-1001, peer_name="q", message_id=1, text="other chat",
                       date_iso=None, embedding=_vec(4, 3))

    fresh = VectorStore(client)  # _dim unknown, like right after a restart
    hits = await fresh.search(user_id=1, embedding=_vec(4, 2), limit=5)
    assert [h.text for h in hits][0] == "hello"
    assert len(hits) == 2  # both chats survive: no id collision

    assert await fresh.search(user_id=1, embedding=_vec(8, 2)) == []
    assert await fresh.search(user_id=2, embedding=_vec(4, 2)) == []
