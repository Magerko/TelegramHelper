from datetime import datetime
from types import SimpleNamespace

from qdrant_client import QdrantClient
from sqlalchemy import select, text

from src.config import settings
from src.core.vector_store import COLLECTION, VectorStore
from src.db.models import Message
from src.db.repo import get_or_create_user, upsert_message
from src.db.session import get_meta, get_session
from src.llm.gemini_provider import GeminiProvider


def vec(hot, n=4):
    v = [0.0] * n
    v[hot] = 1.0
    return v


async def flags():
    async with get_session() as session:
        return list((await session.execute(select(Message.indexed_in_vector))).scalars())


async def seed():
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_message(session, user_id=owner.id, peer_id=5, message_id=1, sender_id=1, sender_name="x",
                             is_outgoing=False, date=datetime(2026, 1, 1), kind="text", text="hello")


async def test_a_new_model_with_the_same_dimension_drops_the_index_and_resets_flags(db):
    await seed()
    client = QdrantClient(":memory:")
    store = VectorStore(client)
    await store.ensure_schema()
    point = dict(user_id=1, peer_id=5, peer_name="p", message_id=1, text="hello", date_iso=None)
    from src.core.vector_store import VectorPoint
    await store.upsert_many([VectorPoint(embedding=vec(0), **point)], signature="openai:model-a")
    async with get_session() as session:
        await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))
    assert client.count(COLLECTION).count == 1

    # same provider, same size, different model
    await store.upsert_many([VectorPoint(embedding=vec(1), **{**point, "message_id": 2})], signature="openai:model-b")

    assert client.count(COLLECTION).count == 1  # only the point of the new model
    assert await flags() == [False]
    assert await get_meta("embedding_signature") == "openai:model-b"

    # old-model vectors are never compared with a query from the other model
    assert await store.search(user_id=1, embedding=vec(0), signature="openai:model-a") == []
    assert len(await store.search(user_id=1, embedding=vec(1), signature="openai:model-b")) == 1


async def test_the_same_model_keeps_the_index(db):
    await seed()
    client = QdrantClient(":memory:")
    store = VectorStore(client)
    from src.core.vector_store import VectorPoint
    point = dict(user_id=1, peer_id=5, peer_name="p", message_id=1, text="hello", date_iso=None)
    await store.upsert_many([VectorPoint(embedding=vec(0), **point)], signature="gemini:m:768")
    async with get_session() as session:
        await session.execute(text("UPDATE messages SET indexed_in_vector = 1"))
    await VectorStore(client).upsert_many(
        [VectorPoint(embedding=vec(1), **{**point, "message_id": 2})], signature="gemini:m:768")
    assert client.count(COLLECTION).count == 2
    assert await flags() == [True]


class FakeModels:
    def __init__(self):
        self.configs = []

    def embed_content(self, model, contents, config=None):
        self.configs.append(config)
        n = len(contents) if isinstance(contents, list) else 1
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[0.1] * 768) for _ in range(n)])


async def test_gemini_embeddings_are_requested_with_a_fixed_dimension():
    provider = GeminiProvider("key")
    provider._client = SimpleNamespace(models=FakeModels())
    vectors = await provider.embed_many(["a", "b"])
    assert len(vectors) == 2 and len(vectors[0]) == 768
    assert provider._client.models.configs[0].output_dimensionality == settings.gemini_embed_dim == 768
    assert provider.embed_signature == "gemini:gemini-embedding-001:768"
