"""Qdrant embedded в data/qdrant. Коллекция messages пересоздаётся при смене размера
embedding'а (смена LLM-провайдера); в этот момент флаги Message.indexed_in_vector
сбрасываются, чтобы /index перестроил индекс, а не считал его готовым."""
import asyncio
import logging
import uuid
from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from src.config import settings
from src.db.session import get_meta, reset_indexed_flags, set_meta


logger = logging.getLogger(__name__)


COLLECTION = "messages"

# Bump when the point layout changes. v1 packed ids into 64-bit ints and chats collided;
# v2 uses uuid5(user, peer, message).
INDEX_SCHEMA_VERSION = 2
_META_KEY = "vector_index_schema"
_SIGNATURE_KEY = "embedding_signature"  # "provider:model[:dim]" the stored vectors were made with

_POINT_NS = uuid.UUID("6f1b6c1e-3d0e-4d55-9a53-5f0c0a3a7d11")


def point_id(user_id: int, peer_id: int, message_id: int) -> str:
    return str(uuid.uuid5(_POINT_NS, f"{user_id}:{peer_id}:{message_id}"))


@dataclass
class VectorHit:
    user_id: int
    peer_id: int
    peer_name: str | None
    message_id: int
    text: str
    date_iso: str | None
    score: float


@dataclass
class VectorPoint:
    user_id: int
    peer_id: int
    peer_name: str | None
    message_id: int
    text: str
    date_iso: str | None
    embedding: list[float]


class VectorStore:
    def __init__(self, client: QdrantClient | None = None) -> None:
        self._client_instance = client
        self._lock = asyncio.Lock()
        self._dim: int | None = None
        self._signature: str | None = None

    @property
    def _client(self) -> QdrantClient:
        # opened lazily: the embedded storage takes a file lock, so importing this module must not do it
        if self._client_instance is None:
            path = settings.data_dir / "qdrant"
            path.mkdir(parents=True, exist_ok=True)
            self._client_instance = QdrantClient(path=str(path))
        return self._client_instance

    def _collection_dim(self) -> int | None:
        existing = {c.name for c in self._client.get_collections().collections}
        if COLLECTION not in existing:
            return None
        return self._client.get_collection(COLLECTION).config.params.vectors.size

    def _create(self, dim: int) -> None:
        self._client.create_collection(
            COLLECTION,
            vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE),
        )
        if self._client.count(COLLECTION, exact=True).count:
            # the old storage file survived the drop and was loaded back: empty it, slow but certain
            logger.warning("Qdrant collection %s came back with old points after a drop; deleting them", COLLECTION)
            self._client.delete(
                COLLECTION, points_selector=qmodels.FilterSelector(filter=qmodels.Filter()), wait=True,
            )

    def _drop(self) -> None:
        # Embedded Qdrant deletes a collection with rmtree(ignore_errors=True) while its storage.sqlite is
        # still open; on Windows the file stays and the next create_collection loads the old points into
        # the new collection. I close that file first. This reaches into qdrant-client internals, so when
        # they change it does nothing and _create cleans up instead.
        local = getattr(self._client, "_client", None)
        collection = getattr(local, "collections", {}).get(COLLECTION)
        close = getattr(collection, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                logger.exception("could not close the local storage of %s", COLLECTION)
        self._client.delete_collection(COLLECTION)

    async def ensure_schema(self) -> None:
        """Run once at startup: rebuilds the index when it was written by an older layout."""
        async with self._lock:
            stored = await get_meta(_META_KEY)
            dim = await asyncio.to_thread(self._collection_dim)
            if stored != str(INDEX_SCHEMA_VERSION):
                if dim is not None:
                    logger.warning("Vector index schema %s -> %s: dropping collection", stored, INDEX_SCHEMA_VERSION)
                    await asyncio.to_thread(self._drop)
                    dim = None
                n = await reset_indexed_flags()
                if n:
                    logger.warning("Vector index will be rebuilt: %d messages queued for re-embedding", n)
                await set_meta(_META_KEY, str(INDEX_SCHEMA_VERSION))
            elif dim is None:
                # DB claims messages are indexed, but the vector storage is gone
                n = await reset_indexed_flags()
                if n:
                    logger.warning("Qdrant collection missing: %d messages queued for re-embedding", n)
            self._dim = dim

    async def _ensure_collection(self, dim: int, signature: str | None = None) -> None:
        if self._dim == dim and (signature is None or signature == self._signature):
            return
        async with self._lock:
            actual = await asyncio.to_thread(self._collection_dim)
            stored = await get_meta(_SIGNATURE_KEY)
            # different model, same size: the vectors are not comparable, so the index has to be rebuilt too
            model_changed = bool(signature and stored and stored != signature)
            if actual != dim or model_changed:
                if actual is not None:
                    logger.warning(
                        "Recreating Qdrant collection %s: dim %s -> %d, embedding model %s -> %s",
                        COLLECTION, actual, dim, stored, signature,
                    )
                    await asyncio.to_thread(self._drop)
                await asyncio.to_thread(self._create, dim)
                # flags describe the old collection; without this /index would skip everything
                await reset_indexed_flags()
            if signature and stored != signature:
                await set_meta(_SIGNATURE_KEY, signature)
            self._dim = dim
            self._signature = signature or stored

    async def upsert_many(self, points: list[VectorPoint], signature: str | None = None) -> None:
        if not points:
            return
        await self._ensure_collection(len(points[0].embedding), signature)
        structs = [
            qmodels.PointStruct(
                id=point_id(p.user_id, p.peer_id, p.message_id),
                vector=p.embedding,
                payload={
                    "user_id": p.user_id,
                    "peer_id": p.peer_id,
                    "peer_name": p.peer_name,
                    "message_id": p.message_id,
                    "text": p.text,
                    "date_iso": p.date_iso,
                },
            )
            for p in points
        ]
        await asyncio.to_thread(self._client.upsert, collection_name=COLLECTION, points=structs)

    async def upsert(
        self,
        *,
        user_id: int,
        peer_id: int,
        peer_name: str | None,
        message_id: int,
        text: str,
        date_iso: str | None,
        embedding: list[float],
    ) -> None:
        await self.upsert_many([VectorPoint(user_id, peer_id, peer_name, message_id, text, date_iso, embedding)])

    async def search(
        self,
        *,
        user_id: int,
        embedding: list[float],
        limit: int = 10,
        peer_id: int | None = None,
        signature: str | None = None,
    ) -> list[VectorHit]:
        if signature is not None:
            stored = await get_meta(_SIGNATURE_KEY)
            if stored is not None and stored != signature:
                return []  # the index was built by another embedding model and is not comparable
        dim = self._dim
        if dim is None:
            dim = await asyncio.to_thread(self._collection_dim)
            self._dim = dim
        # no collection, or the provider was switched and the index is not rebuilt yet
        if dim is None or dim != len(embedding):
            return []

        flt = qmodels.Filter(
            must=[qmodels.FieldCondition(key="user_id", match=qmodels.MatchValue(value=user_id))]
        )
        if peer_id is not None:
            flt.must.append(
                qmodels.FieldCondition(key="peer_id", match=qmodels.MatchValue(value=peer_id))
            )

        def _do() -> list[qmodels.ScoredPoint]:
            return self._client.query_points(
                collection_name=COLLECTION,
                query=embedding,
                limit=limit,
                query_filter=flt,
                with_payload=True,
            ).points

        raw = await asyncio.to_thread(_do)
        return [
            VectorHit(
                user_id=p.payload.get("user_id"),
                peer_id=p.payload.get("peer_id"),
                peer_name=p.payload.get("peer_name"),
                message_id=p.payload.get("message_id"),
                text=p.payload.get("text", ""),
                date_iso=p.payload.get("date_iso"),
                score=float(p.score),
            )
            for p in raw
        ]


vector_store = VectorStore()
