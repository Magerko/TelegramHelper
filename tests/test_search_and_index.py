from datetime import datetime, timedelta

import pytest
from qdrant_client import QdrantClient
from sqlalchemy import select

from src.core import indexer, search_service
from src.core.search_service import hybrid_search, reciprocal_rank_fusion
from src.core.vector_store import VectorStore
from src.db.models import Contact, Message
from src.db.repo import _fts_query_for, get_or_create_user, upsert_contact, upsert_message
from src.db.session import get_session


def test_rrf_rewards_agreement_between_lists():
    fused = reciprocal_rank_fusion({
        "fts": [(1, 1), (1, 2), (1, 3)],
        "vector": [(1, 3), (1, 9), (1, 1)],
    })
    ranked = sorted(fused, key=fused.get, reverse=True)
    assert ranked[0] in {(1, 1), (1, 3)}  # present in both lists
    assert set(ranked[:2]) == {(1, 1), (1, 3)}
    assert fused[(1, 9)] < fused[(1, 1)]


def test_fts_query_uses_stems_for_inflected_words():
    assert _fts_query_for("мебелью") == '"мебел"*'
    assert _fts_query_for("договорились про кухню") == '"договорили"* OR "про"* OR "кухн"*'
    assert _fts_query_for("a") == ""


async def _seed(texts: list[tuple[int, str]]):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        for peer in {p for p, _ in texts}:
            await upsert_contact(session, owner, peer_id=peer, peer_kind="user", display_name=f"Peer{peer}")
        for i, (peer, text) in enumerate(texts, start=1):
            await upsert_message(
                session, user_id=owner.id, peer_id=peer, message_id=i, sender_id=peer, sender_name="x",
                is_outgoing=False, date=datetime(2026, 1, 1) + timedelta(minutes=i), kind="text", text=text,
            )
    return owner


async def test_search_works_without_llm_key_and_without_index(db):
    owner = await _seed([(10, "Выбираем мебель для кухни"), (11, "Совсем про другое"), (10, "Заказал мебелью доставку")])
    hits = await hybrid_search(owner, None, "мебелью", limit=5)
    assert {h.message_id for h in hits} == {1, 3}
    assert all(h.sources == ("fts",) for h in hits)
    assert hits[0].peer_name == "Peer10"


async def test_search_finds_chinese_substrings(db):
    owner = await _seed([(10, "我们明天下午三点在会议室见面"), (11, "hello")])
    hits = await hybrid_search(owner, None, "下午三点", limit=5)
    assert [h.message_id for h in hits] == [1]


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.embed_many_calls: list[int] = []

    @staticmethod
    def _vec(text: str) -> list[float]:
        v = [0.0, 0.0, 0.0]
        v[0 if "кухн" in text else 1 if "сад" in text else 2] = 1.0
        return v

    async def embed(self, text):
        return self._vec(text)

    async def embed_many(self, texts):
        self.embed_many_calls.append(len(texts))
        return [self._vec(t) for t in texts]


async def test_hybrid_fuses_vector_and_text_results(db, monkeypatch):
    store = VectorStore(QdrantClient(":memory:"))
    monkeypatch.setattr(search_service, "vector_store", store)
    monkeypatch.setattr(indexer, "vector_store", store)
    owner = await _seed([(10, "Кухня: выбираем гарнитур"), (10, "Посадили сад"), (10, "Привет, как дела")])
    provider = FakeProvider()
    async with get_session() as session:
        contact = (await session.execute(select(Contact))).scalar_one()
    assert await indexer.index_chat(provider, owner, contact) == 3

    # the query shares no word with message 1, so only the vector side can find it
    hits = await hybrid_search(owner, provider, "кухн", limit=5)
    assert hits and hits[0].message_id == 1
    assert "vector" in hits[0].sources and "fts" in hits[0].sources


async def test_index_uses_batches_and_is_incremental(db, monkeypatch):
    store = VectorStore(QdrantClient(":memory:"))
    monkeypatch.setattr(indexer, "vector_store", store)
    owner = await _seed([(10, f"сообщение номер {i}") for i in range(25)] + [(10, "   ")])
    provider = FakeProvider()
    async with get_session() as session:
        contact = (await session.execute(select(Contact))).scalar_one()

    n = await indexer.index_chat(provider, owner, contact, batch_limit=10)

    assert n == 25
    assert provider.embed_many_calls == [10, 10, 5]  # one request per batch, not per message
    async with get_session() as session:
        flags = (await session.execute(select(Message.indexed_in_vector))).scalars().all()
    assert all(flags)  # the blank message is marked too, so it is not retried forever
    assert await indexer.index_chat(provider, owner, contact) == 0
    assert provider.embed_many_calls == [10, 10, 5]


async def test_failed_batch_keeps_flags_and_does_not_loop(db, monkeypatch):
    monkeypatch.setattr(indexer, "vector_store", VectorStore(QdrantClient(":memory:")))
    owner = await _seed([(10, f"текст {i}") for i in range(6)])

    class Broken(FakeProvider):
        async def embed_many(self, texts):
            raise RuntimeError("boom")

    async with get_session() as session:
        contact = (await session.execute(select(Contact))).scalar_one()
    assert await indexer.index_chat(Broken(), owner, contact, batch_limit=3) == 0
    async with get_session() as session:
        flags = (await session.execute(select(Message.indexed_in_vector))).scalars().all()
    assert not any(flags)
