"""The embedded Qdrant on disk, not ":memory:": on Windows delete_collection cannot remove the open
storage file, and a recreated collection used to come back with the old points."""
from datetime import datetime

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from src.core.vector_store import COLLECTION, VectorPoint, VectorStore
from src.db.repo import get_or_create_user, upsert_message
from src.db.session import get_session


def _seed_collection(client: QdrantClient, dim: int, n: int) -> None:
    client.create_collection(COLLECTION, vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE))
    client.upsert(COLLECTION, points=[
        qmodels.PointStruct(id=i, vector=[0.1 * i] + [0.0] * (dim - 1), payload={"user_id": 1}) for i in range(1, n + 1)
    ])


def _point(dim: int, message_id: int = 1) -> VectorPoint:
    return VectorPoint(1, 5, "p", message_id, "new", None, [0.5] + [0.0] * (dim - 1))


async def test_new_embedding_size_on_disk_gives_an_empty_collection(db, tmp_path):
    client = QdrantClient(path=str(tmp_path / "qdrant"))
    try:
        _seed_collection(client, 8, 5)
        store = VectorStore(client)
        await store.ensure_schema()
        await store.upsert_many([_point(8)], signature="openai:a")  # layout is current; collection is kept

        await store.upsert_many([_point(16)], signature="gemini:b")

        assert client.get_collection(COLLECTION).config.params.vectors.size == 16
        assert client.count(COLLECTION).count == 1
    finally:
        client.close()


async def test_same_size_new_model_on_disk_drops_the_old_vectors(db, tmp_path):
    client = QdrantClient(path=str(tmp_path / "qdrant"))
    try:
        store = VectorStore(client)
        await store.ensure_schema()
        await store.upsert_many([_point(8, m) for m in (1, 2, 3)], signature="openai:a")

        await store.upsert_many([_point(8, 9)], signature="openai:b")

        assert client.count(COLLECTION).count == 1
    finally:
        client.close()


async def test_schema_migration_on_disk_leaves_no_ghost_points(db, tmp_path):
    path = str(tmp_path / "qdrant")
    client = QdrantClient(path=path)
    try:
        _seed_collection(client, 8, 3)  # an index written by the old layout
        async with get_session() as session:
            owner = await get_or_create_user(session, 1)
            await upsert_message(
                session, user_id=owner.id, peer_id=5, message_id=1, sender_id=1, sender_name="x",
                is_outgoing=False, date=datetime(2026, 1, 1), kind="text", text="m",
            )
        store = VectorStore(client)
        await store.ensure_schema()
        await store.upsert_many([_point(8)], signature="openai:a")
        assert client.count(COLLECTION).count == 1
    finally:
        client.close()

    reopened = QdrantClient(path=path)
    try:
        assert reopened.count(COLLECTION).count == 1
    finally:
        reopened.close()


async def test_points_left_by_a_failed_drop_are_removed_on_create(db, tmp_path, monkeypatch):
    # what happens if a future qdrant-client keeps the storage open in a way I cannot reach
    from qdrant_client.local.local_collection import LocalCollection

    client = QdrantClient(path=str(tmp_path / "qdrant"))
    try:
        store = VectorStore(client)
        await store.ensure_schema()
        await store.upsert_many([_point(8, m) for m in (1, 2, 3)], signature="openai:a")
        monkeypatch.setattr(LocalCollection, "close", lambda self: None)

        await store.upsert_many([_point(8, 9)], signature="openai:b")

        assert client.count(COLLECTION).count == 1
    finally:
        monkeypatch.undo()
        client.close()
